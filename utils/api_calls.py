from datetime import datetime, timedelta
from telegram.ext import ContextTypes
from OpenAISingleton import OpenAISingleton
from utils.PostsDistributor import PostDistributor
from common.constants import *
from utils.constants import *
from utils.functions import (
    filter_fixtures,
    generate_lineup_image,
    generate_live_event_image,
    generate_match_image,
    generate_stats_image,
)
from utils.helpers import _get_request, BASE_URL
import sqlalchemy as sa
import logging
import random
import models

log = logging.getLogger(__name__)


async def get_fixture_predictions(fixture_id: int):
    url = f"{BASE_URL}/predictions"
    querystring = {"fixture": fixture_id}

    response = await _get_request(url, querystring)
    return response


async def get_fixture_lineups(fixture_id: int):
    url = f"{BASE_URL}/fixtures/lineups"
    querystring = {"fixture": fixture_id}

    try:

        data = await _get_request(url, querystring)

        if not data:
            return None, None

        home = data[0]
        away = data[1]

        return home, away
    except Exception as e:
        log.error(f"Error fetching lineups: {e}")
        return None, None


async def get_fixture_stats(fixture_id: int):
    url = f"{BASE_URL}/fixtures/statistics"
    querystring = {"fixture": fixture_id}

    response = await _get_request(url, querystring)
    return response


async def get_fixture_events(fixture_id: int):
    url = f"{BASE_URL}/fixtures/events"
    querystring = {"fixture": fixture_id}

    return await _get_request(url=url, params=querystring)


async def get_daily_fixtures():
    now = datetime.now(TIMEZONE)
    today = now.strftime("%Y-%m-%d")
    all_fixtures = []

    url = f"{BASE_URL}/fixtures"
    querystring = {
        "date": today,
        "timezone": TIMEZONE_NAME,
    }

    try:
        fixtures = await _get_request(url, querystring)
        for fixture in fixtures:
            all_fixtures.append(_extract_fixture_data(fixture=fixture))
    except Exception as e:
        log.error(f"Error fetching fixtures: {e}")

    return filter_fixtures(all_fixtures)


def _extract_fixture_data(fixture: dict):
    return {
        "fixture_id": fixture["fixture"]["id"],
        "home_name": fixture["teams"]["home"]["name"],
        "home_id": fixture["teams"]["home"]["id"],
        "away_name": fixture["teams"]["away"]["name"],
        "away_id": fixture["teams"]["away"]["id"],
        "start_time": datetime.fromtimestamp(
            fixture["fixture"]["timestamp"], tz=TIMEZONE
        ),
        "league_id": fixture["league"]["id"],
        "league_name": fixture["league"]["name"],
    }


async def get_fixture_status(fixture_id: int):
    url = f"{BASE_URL}/fixtures"
    querystring = {"id": fixture_id}

    try:
        data = await _get_request(url, querystring)
        return data[0]["fixture"]["status"]["short"]  # FT, NS, 1H, HT, etc.
    except Exception as e:
        log.error(f"Error checking fixture status: {e}")
        return "UNKNOWN"


async def get_fixture(fixture_id: int):
    url = f"{BASE_URL}/fixtures"
    querystring = {"id": fixture_id}

    return await _get_request(url, querystring)


# region Jobs


async def schedule_daily_fixtures(context: ContextTypes.DEFAULT_TYPE):
    # Get today's fixtures
    fixtures = random.shuffle(await get_daily_fixtures())

    if not fixtures:
        return

    post_distributor = PostDistributor()
    with models.session_scope() as s:
        platforms = s.query(models.Platform).all()
        for p in platforms:
            if p.daily_quota:
                post_distributor.add_platform(p)

        distribution, remaining = post_distributor.distribute_posts(fixtures)
        context.bot_data["daily_quota"] = distribution
        context.bot_data[f"daily_percentage_quota"] = {}

        start = len(fixtures) - remaining
        if remaining:
            for p in platforms:
                if p.is_sponsor:
                    p_fixtures = int(
                        p.posts_percentage * len(fixtures[len(fixtures) - remaining :])
                    )
                    end = start + p_fixtures
                    context.bot_data[f"daily_percentage_quota"][p.name] = fixtures[
                        start:end
                    ]
                    start = end

    # Schedule updates for each match with lost time handling
    now = datetime.now(TIMEZONE)
    for fixture in fixtures:
        status = await get_fixture_status(fixture["fixture_id"])

        match_data = {
            **fixture,
            "last_event_id": 0,
        }
        start_time: datetime = fixture["start_time"]

        # Handle matches that already started but haven't finished
        if start_time <= now <= (start_time + timedelta(hours=3)):

            if status != "FT":
                # Match is in progress, schedule immediate monitoring
                context.job_queue.run_once(
                    callback=monitor_live_events,
                    when=10,
                    data={
                        "match": match_data,
                    },
                    name=f"match_update_{fixture['fixture_id']}_monitor",
                    job_kwargs={
                        "id": f"monitor_live_events_{fixture['fixture_id']}",
                        "replace_existing": True,
                    },
                )

                # Check if we missed lineups (if match started less than 55 mins ago)
                if now < (start_time + timedelta(minutes=55)):
                    await _send_pre_match_lineup(match=match_data, context=context)

        # Handle matches that haven't started yet
        elif now < start_time:
            # Schedule lineup posting (55 minutes before)
            lineup_time: datetime = start_time - timedelta(minutes=55)
            context.job_queue.run_once(
                callback=send_pre_match_lineup,
                when=(lineup_time - now).total_seconds(),
                data={
                    "match": match_data,
                },
                name=f"match_update_{fixture['fixture_id']}_lineup",
                job_kwargs={
                    "id": f"send_pre_match_lineup_{fixture['fixture_id']}",
                    "replace_existing": True,
                },
            )

            # Schedule live monitoring
            monitor_start: datetime = start_time - timedelta(minutes=5)
            context.job_queue.run_once(
                callback=monitor_live_events,
                when=(monitor_start - now).total_seconds(),
                data={
                    "match": match_data,
                },
                name=f"match_update_{fixture['fixture_id']}_monitor",
                job_kwargs={
                    "id": f"monitor_live_events_{fixture['fixture_id']}",
                    "replace_existing": True,
                },
            )

        if status == "FT":
            # Match already finished, post stats now
            await _send_post_match_stats(
                fixture_id=match_data["fixture_id"], context=context
            )

    # Send confirmation with status information
    match_list = []
    with models.session_scope() as s:
        country_communities = s.query(models.CountryCommunity).all()
        for fixture in fixtures:
            status = await get_fixture_status(fixture["fixture_id"])
            if status == "NS":
                teams = f"{fixture['home_name']} vs {fixture['away_name']}"
                t = fixture["start_time"].strftime("%H:%M")

                predictions = await get_fixture_predictions(
                    fixture_id=fixture["fixture_id"]
                )
                last_5_meetings = [
                    f"{m['teams']['home']['name'] if m['goals']['home'] > m['goals']['away'] else ''} {m['goals']['home']}-{m['goals']['away']} {m['teams']['away']['name'] if m['goals']['away'] > m['goals']['home'] else ''}"
                    for m in predictions["h2h"]
                ]
                odds = {
                    "home": predictions["predictions"]["percent"]["home"],
                    "draw": predictions["predictions"]["percent"]["draw"],
                    "away": predictions["predictions"]["percent"]["away"],
                }

                match_img = generate_match_image(
                    teams=teams,
                    start_time=t,
                    last_5_meetings=last_5_meetings,
                    odds=odds,
                )
                for c in country_communities:
                    await context.bot.send_photo(
                        chat_id=c.id,
                        photo=match_img,
                        caption=teams + "\n" + t,
                    )

            status_emoji = {
                "NS": "⏳",
                "1H": "⚽ 1H",
                "HT": "⏸ HT",
                "2H": "⚽ 2H",
                "FT": "✅ FT",
            }.get(status, "❓")
            match_list.append(
                f"• {status_emoji} {teams} " f"({fixture['league_name']}) at {t}"
            )

        for c in country_communities:
            await context.bot.send_message(
                chat_id=c.id,
                text=(
                    f"📅 <b>Today's Matches:</b>\n\n" + "\n".join(match_list) + "\n\n"
                    f"Total matches: {len(fixtures)}\n"
                    f"⏰ Last update: {now.strftime('%H:%M')}"
                ),
            )


async def send_pre_match_lineup(context: ContextTypes.DEFAULT_TYPE):
    match = context.job.data["match"]
    await _send_pre_match_lineup(match=match, context=context)


async def _send_pre_match_lineup(match, context: ContextTypes.DEFAULT_TYPE):
    home_lineup_data, away_lineup_data = await get_fixture_lineups(match["fixture_id"])

    if home_lineup_data and away_lineup_data:

        def extract_players(team_data):
            return [
                {"number": p["player"]["number"], "name": p["player"]["name"]}
                for p in team_data["startXI"]
            ]

        # Generate lineup image for both teams on one field
        lineup_img = generate_lineup_image(
            home_team=match["home_name"],
            away_team=match["away_name"],
            formation_home=home_lineup_data["formation"],
            formation_away=away_lineup_data["formation"],
            coach_home=home_lineup_data["coach"]["name"],
            coach_away=away_lineup_data["coach"]["name"],
            players_home=extract_players(home_lineup_data),
            players_away=extract_players(away_lineup_data),
        )

        players_home_list = ", ".join(
            p["name"] for p in extract_players(home_lineup_data)
        )
        players_away_list = ", ".join(
            p["name"] for p in extract_players(away_lineup_data)
        )

        prompt = (
            f"The confirmed lineups for {match['home_name']} vs {match['away_name']} are set.\n"
            f"Home formation: {home_lineup_data['formation']} (coach: {home_lineup_data['coach']['name']})\n"
            f"Home lineup: {players_home_list}\n"
            f"Away formation: {away_lineup_data['formation']} (coach: {away_lineup_data['coach']['name']})\n"
            f"Away lineup: {players_away_list}\n\n"
            "Write a short, exciting 3-line analysis for fans that includes:\n"
            "1. Tactical expectations from formations\n"
            "2. Possible impact players ONLY from the confirmed lineup\n"
            "3. End with: 'Want exclusive pre-match insights? Get your Player account through us now!'"
        )

        analysis = await OpenAISingleton.send_message(
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
        )
    with models.session_scope() as s:
        country_communities = s.query(models.CountryCommunity).all()
        for c in country_communities:
            await context.bot.send_photo(
                chat_id=c.id,
                photo=lineup_img,
                caption=(
                    f"⚠️ <b>{match['home_name']} vs {match['away_name']} - Confirmed Lineups</b>\n\n"
                    f"{analysis}\n\n⏰ Kickoff at <code>{match['start_time'].strftime('%H:%M')}</code>"
                ),
                parse_mode="HTML",
            )


async def monitor_live_events(context: ContextTypes.DEFAULT_TYPE):
    """Enhanced monitoring with match completion detection"""
    match: dict = context.job.data["match"]

    # First check if match has ended
    status = await get_fixture_status(match["fixture_id"])
    if status == "FT":
        # Match finished, post stats and remove monitoring job
        await _send_post_match_stats(fixture_id=match["fixture_id"], context=context)
        context.job.schedule_removal()
        return

    # Proceed with normal event monitoring if match is still ongoing
    events = await get_fixture_events(match["fixture_id"])

    if not events:
        return

    last_event_id = match.get("last_event_id", 0)
    for event in events[last_event_id + 1 :]:
        if event["type"].lower() in ["goal", "redcard", "penalty"]:
            emoji = {"goal": "⚽", "redcard": "🟥", "penalty": "🎯"}.get(
                event["type"].lower(), "ℹ"
            )

            live_event_img = generate_live_event_image(event=event["type"])

            message = (
                f"{emoji} <b>{event['type'].upper()}</b> {emoji}\n"
                f"<b>{event['player']['name']}</b> ({event['team']['name']})\n"
                f"⏱️ Minute: <code>{event['time']['elapsed']}'</code>"
            )

            with models.session_scope() as s:
                country_communities = s.query(models.CountryCommunity).all()
                for c in country_communities:
                    await context.bot.send_photo(
                        chat_id=c.id,
                        photo=live_event_img,
                        caption=message,
                    )
            match["last_event_id"] = events.index(event)

    context.job_queue.run_once(
        callback=monitor_live_events,
        when=10,
        data={
            "match": match,
        },
        name=f"match_update_{match['fixture_id']}_monitor",
        job_kwargs={
            "id": f"monitor_live_events_{match['fixture_id']}",
            "replace_existing": True,
        },
    )


async def _send_post_match_stats(fixture_id: int, context: ContextTypes.DEFAULT_TYPE):
    stats_data = await get_fixture_stats(fixture_id)
    fix = await get_fixture(fixture_id)

    if stats_data:
        team1, stats1, team2, stats2 = extract_stats(stats_data)
        summary_stats = generate_stats_summary(
            team1=team1, team2=team2, stats1=stats1, stats2=stats2
        )
        summary = await generate_match_summary(
            team1=team1,
            team2=team2,
            summary_stats=summary_stats,
            final_score=f"{fix[0]['teams']['home']['name']} {fix[0]['goals']['home']}-{fix[0]['goals']['away']} {fix[0]['teams']['away']['name']}",
        )
        stats_img = generate_stats_image(
            team1=team1, stats1=stats1, team2=team2, stats2=stats2
        )
        with models.session_scope() as s:
            country_communities = s.query(models.CountryCommunity).all()
            for c in country_communities:
                await context.bot.send_photo(
                    chat_id=c.id,
                    photo=stats_img,
                    caption=summary,
                )


def extract_stats(json_data: list[dict]):
    team1 = json_data[0]["team"]["name"]
    stats1 = {item["type"]: item["value"] for item in json_data[0]["statistics"]}
    team2 = json_data[1]["team"]["name"]
    stats2 = {item["type"]: item["value"] for item in json_data[1]["statistics"]}
    return team1, stats1, team2, stats2


def generate_stats_summary(team1: str, team2: str, stats1: dict, stats2: dict):
    summary_stats = []
    for key in ["Ball Possession", "Total Shots", "Passes %", "Shots on Goal"]:
        val1 = stats1.get(key, "N/A")
        val2 = stats2.get(key, "N/A")
        summary_stats.append(f"- {key}: {team1} ({val1}) / {team2} ({val2})")
    return summary_stats


async def generate_match_summary(
    team1: str, team2: str, summary_stats: list, final_score: str = None
):
    extra_facts = []
    if final_score:
        extra_facts.append(f"Final score: {final_score}")
    for stat in summary_stats:
        if (
            "card" in stat.lower()
            or "goal" in stat.lower()
            or "penalty" in stat.lower()
        ):
            extra_facts.append(stat)

    prompt = (
        f"You are a professional football match analyst. Write a concise, stylish match summary (max 5 lines) for the game between {team1} and {team2}, using ONLY the statistics and final facts below.\n"
        "- Start with a storytelling, atmospheric sentence, but every statement must be directly supported by the provided data.\n"
        "- Weave all stats naturally: possession, shots, goals, fouls, cards, corners, etc.\n"
        "- Mention the final score clearly if available.\n"
        "- Highlight any key facts (goals, cards, penalties) if given.\n"
        "- Avoid any invented context, names, or drama.\n"
        "- End with a single, smart call-to-action inviting the reader to get a Player account for more insights.\n\n"
        f"Match: {team1} vs {team2}\n"
        f"{'Final score: ' + final_score if final_score else ''}\n"
        "Stats:\n" + "\n".join(summary_stats)
    )

    analysis = await OpenAISingleton.send_message(
        messages=[
            {
                "role": "user",
                "content": prompt,
            }
        ]
    )

    cta = "\n\n" + random.choice(CTA_LIST)
    return analysis + cta
