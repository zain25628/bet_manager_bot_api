import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, Arc
from PIL import Image, ImageDraw, ImageFont
from utils.constants import LEAGUES
import math
import os
import logging

log = logging.getLogger(__name__)


def filter_fixtures(fixtures: list, sport: str = "football"):
    league_ids = [l["id"] for l in LEAGUES[sport].values()]
    return [fix for fix in fixtures if fix["league_id"] in league_ids]


def format_football_stats(stats):
    return (
        f"Form: {stats['form']} | "
        f"Record: {stats['fixtures']['wins']['total']}-{stats['fixtures']['draws']['total']}-{stats['fixtures']['loses']['total']} | "
        f"GF: {stats['goals']['for']['total']['total']} ({stats['goals']['for']['average']['total']}/game) | "
        f"GA: {stats['goals']['against']['total']['total']} ({stats['goals']['against']['average']['total']}/game) | "
        f"CS: {stats['clean_sheet']['total']}"
    )


def generate_stats_image(
    team1: str,
    stats1: dict,
    team2: str,
    stats2: dict,
    sponsor_logo_path: str = None,
    output_path: str = "media/stats.png",
):
    labels = list(stats1.keys())

    v1, v2 = [], []
    for k in labels:
        a = stats1.get(k, 0) or 0
        b = stats2.get(k, 0) or 0
        try:
            a = float(str(a).strip("%"))
            b = float(str(b).strip("%"))
        except Exception:
            a, b = 0.0, 0.0
        v1.append(a)
        v2.append(b)

    n = len(labels)
    y = range(n)
    totals = [a + b for a, b in zip(v1, v2)]

    max_val = max(totals) if totals else 1
    pad = max_val * 0.15

    fig_h = max(6, 0.5 * n + 2)

    # Set dark background style
    plt.style.use("dark_background")
    fig, ax = plt.subplots(figsize=(12, fig_h))

    # Set figure background color to dark
    fig.patch.set_facecolor("#0a2a1a")  # Very dark green
    ax.set_facecolor("#143d29")  # Dark green

    left_vals = [-x for x in v1]
    right_vals = v2

    bar_left = ax.barh(
        y, left_vals, height=0.4, color="#3498db", label=team1
    )  # Brighter blue
    bar_right = ax.barh(
        [i + 0.4 for i in y], right_vals, height=0.4, color="#e74c3c", label=team2
    )  # Brighter red

    ax.axvline(0, color="white", lw=1)  # White center line
    ax.set_yticks([i + 0.2 for i in y], labels)
    ax.set_xlim(-(max_val + pad), max_val + pad)
    ax.set_title("Match Statistics", color="white", fontsize=16, fontweight="bold")
    ax.legend(loc="upper right", facecolor="#2c2c2c", edgecolor="#444444")

    # Customize axis colors
    ax.tick_params(colors="white")
    for spine in ax.spines.values():
        spine.set_color("#444444")

    # Add TipsterHub text in the middle
    ax.text(
        x=0,
        y=n / 2,
        s="TipsterHub",
        ha="center",
        va="center",
        fontsize=50,
        color="orange",
        weight="bold",
        alpha=0.15,  # More subtle on dark background
        transform=ax.get_yaxis_transform(),
    )

    # Team 1 values - adjusted for dark background
    for i, rect in enumerate(bar_left):
        val = v1[i]
        tot = totals[i] or 1
        pct = (val / tot) * 100
        ax.text(
            rect.get_width() - pad * 0.05,
            rect.get_y() + rect.get_height() / 2,
            f"{int(val)}\n{pct:.1f}%",
            ha="right",
            va="center",
            fontsize=8,
            color="white",
            weight="bold",
        )

    # Team 2 values - adjusted for dark background
    for i, rect in enumerate(bar_right):
        val = v2[i]
        tot = totals[i] or 1
        pct = (val / tot) * 100
        ax.text(
            rect.get_width() + pad * 0.05,
            rect.get_y() + rect.get_height() / 2,
            f"{int(val)}\n{pct:.1f}%",
            ha="left",
            va="center",
            fontsize=8,
            color="white",
            weight="bold",
        )

    # Total values - adjusted for dark background
    for i, tot in enumerate(totals):
        ax.text(
            0,
            i + 0.2,
            f"{int(tot)}",
            ha="center",
            va="center",
            fontsize=9,
            weight="bold",
            color="white",
            bbox=dict(boxstyle="round,pad=0.2", fc="#2c2c2c", ec="#555555", lw=1),
        )

    plt.tight_layout()

    # Save to temporary file first with transparent background
    temp_path = output_path + ".temp.png"
    plt.savefig(
        temp_path,
        format="png",
        dpi=150,
        bbox_inches="tight",
        facecolor=fig.get_facecolor(),
        edgecolor="none",
    )
    plt.close(fig)

    # Now add watermarks and logo using PIL
    background = Image.open(temp_path).convert("RGBA")
    W, H = background.size

    if sponsor_logo_path:
        # ========== Professional Watermark ==========
        try:
            sponsor_logo = Image.open(sponsor_logo_path).convert("RGBA")

            # Create watermark pattern
            wm_size = (int(W * 0.2), int(W * 0.08))
            sponsor_wm = sponsor_logo.resize(wm_size, Image.Resampling.LANCZOS)

            # Apply transparency for dark background
            wm_alpha = sponsor_wm.split()[3]
            wm_alpha = wm_alpha.point(
                lambda x: int(x * 0.10)
            )  # More subtle on dark background
            sponsor_wm.putalpha(wm_alpha)

            # Create diagonal pattern for watermarks
            angle = 30
            x_spacing = int(wm_size[0] * 1.8)  # More spacing on dark background
            y_spacing = int(wm_size[1] * 2.5)

            for y in range(-H, H * 2, y_spacing):
                for x in range(-W, W * 2, x_spacing):
                    x_offset = int(x + (y * math.tan(math.radians(angle))))
                    if x_offset < W and y < H:
                        background.alpha_composite(sponsor_wm, (x_offset, y))

        except Exception as e:
            log.error(f"Watermark processing error: {e}")

        # ========== Sponsor Logo (Top Right) ==========
        try:
            # Resize logo appropriately
            logo_size = (240, 80)  # Slightly smaller for dark background
            sponsor_main = sponsor_logo.resize(logo_size, Image.Resampling.LANCZOS)

            # Position in top right with some margin
            logo_x = 40
            logo_y = 40

            # Place the logo directly
            background.alpha_composite(sponsor_main, (logo_x, logo_y))

        except Exception as e:
            log.error(f"Sponsor logo processing error: {e}")

    # Save the final image
    background.save(output_path, format="PNG", quality=95)

    # Remove temporary file
    try:
        os.remove(temp_path)
    except:
        pass

    log.info(f"Infographic saved to: {output_path}")

    return output_path


def generate_lineup_image(
    home_team: str,
    away_team: str,
    formation_home: str,
    formation_away: str,
    coach_home: str,
    coach_away: str,
    players_home: list[dict],
    players_away: list[dict],
    sponsor_logo_path: str = None,
    output_path: str = "media/lineup.png",
):

    # Change figure size to accommodate vertical layout
    fig, ax = plt.subplots(figsize=(10, 16))  # Taller figure for vertical layout

    # خلفية الملعب
    ax.set_facecolor("#065C32")
    ax.set_xticks([])
    ax.set_yticks([])

    # Vertical pitch dimensions (now 100 tall, 70 wide)
    pitch_width = 70
    pitch_height = 100

    # حدود الملعب (vertical)
    pitch = Rectangle(
        xy=(15, 0),  # Shifted right to center in the figure
        width=pitch_width,
        height=pitch_height,
        fill=False,
        edgecolor="white",
        lw=2,
    )
    ax.add_patch(pitch)

    # منتصف الملعب وخط المنتصف (now horizontal)
    ax.plot(
        [15, 15 + pitch_width],  # Horizontal line across width
        [pitch_height / 2, pitch_height / 2],
        color="white",
        lw=2,
    )
    center_circle = Arc(
        xy=(15 + pitch_width / 2, pitch_height / 2),  # Center point
        width=20,
        height=20,
        angle=90,  # Rotated 90 degrees for vertical pitch
        theta1=0,
        theta2=360,
        color="white",
        lw=2,
    )
    ax.add_patch(center_circle)
    ax.plot(
        15 + pitch_width / 2,
        pitch_height / 2,
        marker="o",
        color="white",
    )

    # أسماء الفرق والتشكيلات (now stacked vertically)
    ax.text(
        x=15 + pitch_width / 2,
        y=pitch_height + 8,
        s=f"{home_team} ({formation_home})",
        ha="center",
        va="top",
        fontsize=16,
        color="white",
        weight="bold",
    )
    ax.text(
        x=15 + pitch_width / 2,
        y=-8,
        s=f"{away_team} ({formation_away})",
        ha="center",
        va="bottom",
        fontsize=16,
        color="white",
        weight="bold",
    )

    # أسماء المدربين (moved to sides)
    ax.text(
        x=5,
        y=pitch_height / 2,
        s=f"Coach: {coach_home}",
        ha="left",
        va="center",
        fontsize=12,
        color="white",
        style="italic",
        rotation=90,
    )
    ax.text(
        x=15 + pitch_width + 5,
        y=pitch_height / 2,
        s=f"Coach: {coach_away}",
        ha="right",
        va="center",
        fontsize=12,
        color="white",
        style="italic",
        rotation=270,
    )

    # شعار 888STARZ بشكل واضح (centered)
    ax.text(
        x=15 + pitch_width / 2,
        y=pitch_height / 2,
        s="TipsterHub",
        ha="center",
        va="center",
        fontsize=50,
        color="orange",
        weight="bold",
        alpha=0.2,
    )

    def plot_team(
        y_min: float,
        y_max: float,
        formation: str,
        players: list[dict],
        team_color: str,
        reverse=False,
    ):
        if reverse:
            players = list(reversed(players))
            formation_numbers = list(map(int, reversed(formation.split("-"))))
            formation_numbers.append(1)
        else:
            formation_numbers = list(map(int, formation.split("-")))
            formation_numbers.insert(0, 1)
        total_lines = len(formation_numbers)
        y_spacing = (y_max - y_min) / (total_lines - 1)
        current_player = 0

        for line_idx, players_in_line in enumerate(formation_numbers):
            y = y_min + line_idx * y_spacing
            x_spacing = pitch_width / (players_in_line + 1)

            for i in range(players_in_line):
                if current_player >= len(players):
                    break
                x = 15 + (i + 1) * x_spacing

                shadow = Circle(
                    xy=(x + 0.3, y - 0.3),
                    radius=3,
                    color="black",
                    alpha=0.3,
                )
                player_circle = Circle(
                    xy=(x, y),
                    radius=3,
                    color=team_color,
                    ec="white",
                    lw=1.5,
                )

                ax.add_patch(shadow)
                ax.add_patch(player_circle)

                ax.text(
                    x=x,
                    y=y,
                    s=players[current_player]["number"],
                    fontsize=9,
                    ha="center",
                    va="center",
                    color="white",
                    weight="bold",
                )

                ax.text(
                    x=x,
                    y=y - 4,
                    s=players[current_player]["name"],
                    fontsize=7,
                    ha="center",
                    va="top",
                    color="white",
                )

                current_player += 1

    # المضيف
    plot_team(
        y_min=pitch_height / 2 + 10,
        y_max=pitch_height - 10,
        formation=formation_home,
        players=players_home,
        team_color="#1f77b4",
        reverse=True,
    )

    # الضيف
    plot_team(
        y_min=10,
        y_max=pitch_height / 2 - 10,
        formation=formation_away,
        players=players_away,
        team_color="#d62728",
        reverse=False,
    )

    plt.xlim(0, 15 + pitch_width + 15)
    plt.ylim(-15, pitch_height + 15)

    # حفظ الصورة إلى ملف مؤقت أولاً
    temp_path = output_path + ".temp.png"
    plt.savefig(
        temp_path, format="png", dpi=300, bbox_inches="tight", facecolor="#065C32"
    )
    plt.close(fig)

    # Open the generated image
    background = Image.open(temp_path).convert("RGBA")
    W, H = background.size

    if sponsor_logo_path:
        # ========== Professional Watermark ==========
        try:
            sponsor_logo = Image.open(sponsor_logo_path).convert("RGBA")

            # Create watermark pattern with better spacing and subtlety
            wm_size = (int(W * 0.2), int(W * 0.08))  # Slightly smaller for elegance
            sponsor_wm = sponsor_logo.resize(wm_size, Image.Resampling.LANCZOS)

            # Apply more professional transparency
            wm_alpha = sponsor_wm.split()[3]
            wm_alpha = wm_alpha.point(
                lambda x: int(x * 0.15)
            )  # More subtle (15% opacity)
            sponsor_wm.putalpha(wm_alpha)

            # Create diagonal pattern for watermarks
            angle = 30  # Diagonal angle
            x_spacing = int(wm_size[0] * 1.5)
            y_spacing = int(wm_size[1] * 2)

            for y in range(-H, H * 2, y_spacing):
                for x in range(-W, W * 2, x_spacing):
                    # Calculate diagonal position
                    x_offset = int(x + (y * math.tan(math.radians(angle))))
                    if x_offset < W and y < H:
                        background.alpha_composite(sponsor_wm, (x_offset, y))

        except Exception as e:
            log.error(f"Watermark processing error: {e}")

        # ========== Sponsor Logo (Top Right) ==========
        try:
            # Resize logo appropriately
            logo_size = (600, 200)  # Reasonable size for top-right placement
            sponsor_main = sponsor_logo.resize(logo_size, Image.Resampling.LANCZOS)

            # Position in top right with some margin
            logo_x = W - logo_size[0] - 40
            logo_y = 40

            # Place the logo directly
            background.alpha_composite(sponsor_main, (logo_x, logo_y))

        except Exception as e:
            log.error(f"Sponsor logo processing error: {e}")

    # Save the final image with watermarks and logo
    background.save(output_path, format="PNG", quality=95)

    os.remove(temp_path)

    log.info(f"Lineup image saved to: {output_path}")

    return output_path


def generate_match_image(
    teams: str,
    start_time: str,
    last_5_meetings: list[str],
    odds: dict,
    sponsor_logo_path: str = None,
    output_path="media/match.png",
):
    # Open background
    match_temp_path = "assets/match_temp.jpg"
    background = Image.open(match_temp_path).convert("RGBA")
    W, H = background.size
    draw = ImageDraw.Draw(background, "RGBA")

    if sponsor_logo_path:
        # ========== Professional Watermark ==========
        try:
            sponsor_logo = Image.open(sponsor_logo_path).convert("RGBA")
            wm_size = (int(W * 0.2), int(W * 0.08))
            sponsor_wm = sponsor_logo.resize(wm_size, Image.Resampling.LANCZOS)
            wm_alpha = sponsor_wm.split()[3].point(lambda x: int(x * 0.15))
            sponsor_wm.putalpha(wm_alpha)
            angle = 30
            x_spacing = int(wm_size[0] * 1.5)
            y_spacing = int(wm_size[1] * 2)
            for y in range(-H, H * 2, y_spacing):
                for x in range(-W, W * 2, x_spacing):
                    x_offset = int(x + (y * math.tan(math.radians(angle))))
                    if x_offset < W and y < H:
                        background.alpha_composite(sponsor_wm, (x_offset, y))
        except Exception as e:
            log.error(f"Watermark processing error: {e}")

        # ========== Sponsor Logo (Top Right Capsule) ==========
        try:
            logo_size = (240, 80)
            sponsor_main = sponsor_logo.resize(logo_size, Image.Resampling.LANCZOS)
            # كبسولة خفيفة خلف الشعار
            cap_x = W - logo_size[0] - 40
            cap_y = 200
            background.alpha_composite(sponsor_main, (cap_x, cap_y))
        except Exception as e:
            log.error(f"Sponsor logo processing error: {e}")

    # ========== Text Content (Centered) ==========
    font_title = _safe_font(90, bold=True)
    font_time = _safe_font(55, bold=False)
    font_head = _safe_font(50, bold=True)
    font_meet = _safe_font(42, bold=False)

    # Teams centered with subtle shadow
    teams_bbox = draw.textbbox((0, 0), teams, font=font_title)
    teams_width = teams_bbox[2] - teams_bbox[0]
    text_x = (W - teams_width) // 2
    text_y = int(H * 0.34)
    draw.text((text_x + 2, text_y + 2), teams, font=font_title, fill=(0, 0, 0, 130))
    draw.text((text_x, text_y), teams, font=font_title, fill=(255, 255, 255))

    # Time centered
    time_bbox = draw.textbbox((0, 0), start_time, font=font_time)
    time_width = time_bbox[2] - time_bbox[0]
    time_x = (W - time_width) // 2
    time_y = text_y + 115
    draw.text((time_x + 1, time_y + 1), start_time, font=font_time, fill=(0, 0, 0, 120))
    draw.text((time_x, time_y), start_time, font=font_time, fill=(20, 200, 90))

    # ========== Three Probability Circles ==========
    # مواضع الدوائر تحت التوقيت مباشرة
    ring_radius = 70
    gap = 40
    total_w = ring_radius * 2 * 3 + gap * 2
    start_x = (W - total_w) // 2 + ring_radius
    center_y = time_y + 180

    # خطوط للدوائر
    font_center = _safe_font(36, bold=True)
    font_label = _safe_font(28, bold=False)

    _draw_ring_gauge(
        draw,
        (start_x + 0 * (ring_radius * 2 + gap), center_y),
        ring_radius,
        odds["home"],
        (20, 200, 90, 255),
        "Win Home",
        font_center,
        font_label,
    )
    _draw_ring_gauge(
        draw,
        (start_x + 1 * (ring_radius * 2 + gap), center_y),
        ring_radius,
        odds["draw"],
        (180, 180, 180, 255),
        "Draw",
        font_center,
        font_label,
    )
    _draw_ring_gauge(
        draw,
        (start_x + 2 * (ring_radius * 2 + gap), center_y),
        ring_radius,
        odds["away"],
        (230, 70, 70, 255),
        "Win Away",
        font_center,
        font_label,
    )

    # Last 5 Meetings (centered header, left-aligned items)
    meets_header = "Last 5 Meetings:"
    header_bbox = draw.textbbox((0, 0), meets_header, font=font_head)
    header_width = header_bbox[2] - header_bbox[0]
    header_x = (W - header_width) // 2
    meets_y = center_y + ring_radius + 70
    draw.text((header_x, meets_y), meets_header, font=font_head, fill=(20, 200, 90))

    y = meets_y + 60
    for match in last_5_meetings:
        mw = draw.textbbox((0, 0), f"• {match}", font=font_meet)[2]
        mx = (W - mw) // 2
        draw.text((mx, y), f"• {match}", font=font_meet, fill=(255, 255, 255))
        y += 50

    background.save(output_path, "PNG", quality=95)
    return output_path


def generate_live_event_image(
    event: dict,
    output_path: str = "media/live_event.png",
):
    # افتح القالب الثابت
    base_template_path: str = "assets/live_event_temp.jpg"
    img = Image.open(base_template_path).convert("RGBA")
    draw = ImageDraw.Draw(img)

    # الخط الافتراضي (ما يحتاج تحميل)
    font_title = _safe_font(90, bold=True)
    font_player = _safe_font(55, bold=False)
    font_team = _safe_font(48, bold=False)
    font_minute = _safe_font(42, bold=True)

    # Event type with emoji
    title = (event.get("type") or "").upper()

    player_name = (event.get("player", {}) or {}).get("name", "")
    team_name = (event.get("team", {}) or {}).get("name", "")
    minute_val = (event.get("time", {}) or {}).get("elapsed", "")
    minute = f"{minute_val}'" if str(minute_val).strip() else ""

    W, H = img.size
    x_center = W // 2

    # Calculate positions with better spacing
    # Title at top third
    y_title = H // 3 + 40

    # Player name centered
    y_player = H // 2 + 50

    # Team name below player
    y_team = H // 2 + 120

    # Minute at bottom third
    y_minute = 2 * H // 3 + 100

    # Add subtle shadow/drop shadow for better readability
    shadow_offset = 2

    # Draw title with shadow
    draw.text(
        (x_center + shadow_offset, y_title + shadow_offset),
        title,
        font=font_title,
        fill=(0, 0, 0, 150),
        anchor="mm",
    )
    draw.text((x_center, y_title), title, font=font_title, fill="white", anchor="mm")

    # Draw player name with shadow
    if player_name:
        draw.text(
            (x_center + shadow_offset, y_player + shadow_offset),
            player_name,
            font=font_player,
            fill=(0, 0, 0, 150),
            anchor="mm",
        )
        draw.text(
            (x_center, y_player),
            player_name,
            font=font_player,
            fill="orange",
            anchor="mm",
        )

    # Draw team name with shadow
    if team_name:
        draw.text(
            (x_center + shadow_offset, y_team + shadow_offset),
            team_name,
            font=font_team,
            fill=(0, 0, 0, 150),
            anchor="mm",
        )
        draw.text(
            (x_center, y_team), team_name, font=font_team, fill="#FFD700", anchor="mm"
        )  # Gold color

    # Draw minute with shadow and clock icon
    if minute:
        minute_text = f"{minute}"
        draw.text(
            (x_center + shadow_offset, y_minute + shadow_offset),
            minute_text,
            font=font_minute,
            fill=(0, 0, 0, 150),
            anchor="mm",
        )
        draw.text(
            (x_center, y_minute),
            minute_text,
            font=font_minute,
            fill="#90EE90",
            anchor="mm",
        )  # Light green

    # Optional: Add a subtle divider line between sections
    line_y = H // 2 + 95
    draw.line(
        [(x_center - 150, line_y), (x_center + 150, line_y)],
        fill=(255, 255, 255, 100),
        width=2,
    )

    # حفظ
    img.save(output_path, format="PNG", quality=95)
    log.info(f"[+] Event image saved: {output_path}")

    return output_path


def _safe_font(size, bold=False):
    try:
        if bold:
            return ImageFont.truetype("arialbd.ttf", size)
        return ImageFont.truetype("arial.ttf", size)
    except:
        # Fallback DejaVu في حال ما توفر Arial
        return ImageFont.truetype(
            (
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
                if bold
                else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
            ),
            size,
        )


def _draw_ring_gauge(
    draw: ImageDraw.ImageDraw,
    center,
    radius,
    percent,
    color,
    label,
    font_center,
    font_label,
):
    """
    يرسم حلقة تقدم (Arc) بنسبة percent داخل دائرة، مع رقم في الوسط وعنوان تحتها.
    """
    cx, cy = center
    # خلفية الدائرة
    bbox = (cx - radius, cy - radius, cx + radius, cy + radius)
    # حلقة خلفية باهتة
    draw.arc(bbox, start=0, end=360, fill=(255, 255, 255, 90), width=10)
    # القوس الملوّن (من -90 درجة حتى النسبة)
    sweep = int(360 * max(0, min(100, percent)) / 100)
    draw.arc(bbox, start=-90, end=-90 + sweep, fill=color, width=12)
    # النص في الوسط
    txt = f"{int(round(percent))}%"
    tw, th = draw.textbbox((0, 0), txt, font=font_center)[2:]
    draw.text((cx - tw // 2, cy - th // 2), txt, font=font_center, fill=(255, 255, 255))
    # العنوان تحت الدائرة
    lw, lh = draw.textbbox((0, 0), label, font=font_label)[2:]
    draw.text(
        (cx - lw // 2, cy + radius + 10), label, font=font_label, fill=(220, 220, 220)
    )
