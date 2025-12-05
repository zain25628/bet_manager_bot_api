from telegram import Update
from telegram.ext.filters import BaseFilter


class Account(BaseFilter):

    def filter(self, update: Update):
        # TODO
        return True
