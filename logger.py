import csv
import datetime
import requests
import logging
import config

# Setup internal logging for the logger module itself
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BotLogger:
    """
    Handles logging of trading events to a CSV file.
    """
    def __init__(self, filename='trades.log'):
        self.filename = filename
        # Initialize CSV file with headers if it doesn't exist
        try:
            with open(self.filename, 'x', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['Timestamp', 'Event', 'Symbol', 'Price', 'Side', 'Quantity', 'Message'])
        except FileExistsError:
            pass

    def log(self, event, symbol, price=None, side=None, quantity=None, message=""):
        '''Log a trading event to the CSV file.'''
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        with open(self.filename, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([timestamp, event, symbol, price, side, quantity, message])
        logger.info(f"Logged {event}: {message}")

class TelegramNotifier:
    """
    Sends notifications to a Telegram chat.
    """
    def __init__(self):
        self.token = config.TELEGRAM_BOT_TOKEN
        self.chat_id = config.TELEGRAM_CHAT_ID

    def send_message(self, message):
        '''Send a text message via the Telegram Bot API.'''
        if not self.token or not self.chat_id:
            logger.warning("Telegram credentials missing. Skipping notification.")
            return

        url = f"https://api.telegram.org/bot{self.token}/sendMessage"
        payload = {
            'chat_id': self.chat_id,
            'text': message,
            'parse_mode': 'Markdown'
        }
        try:
            response = requests.post(url, data=payload, timeout=10)
            response.raise_for_status()
        except Exception as e:
            logger.error(f"Failed to send Telegram message: {e}")
