import csv
import os
import datetime
import requests
import logging

# Set up basic configuration for internal logger to capture errors in this module
logging.basicConfig(level=logging.ERROR, format='%(asctime)s - %(levelname)s - %(message)s')

LOG_FILE = 'trades.log'

# Read Telegram credentials from environment variables
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')


def log_trade(action, symbol, price, quantity, trade_type, timestamp=None):
    """
    Log a trade event to the CSV log file.

    Args:
        action (str): The action of the trade event (e.g., 'ENTRY', 'STOP', 'TAKE_PROFIT').
        symbol (str): The trading symbol.
        price (float): The trade price.
        quantity (float): The quantity traded.
        trade_type (str): The type of the trade (e.g., 'LONG', 'SHORT').
        timestamp (datetime, optional): The time of the event. Uses current time if None.
    """
    if timestamp is None:
        timestamp = datetime.datetime.utcnow()

    file_exists = os.path.isfile(LOG_FILE)

    try:
        with open(LOG_FILE, mode='a', newline='') as file:
            fieldnames = ['timestamp', 'action', 'symbol', 'price', 'quantity', 'trade_type']
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            if not file_exists:
                writer.writeheader()
            writer.writerow({
                'timestamp': timestamp.isoformat(),
                'action': action,
                'symbol': symbol,
                'price': price,
                'quantity': quantity,
                'trade_type': trade_type
            })
    except Exception as e:
        logging.error(f"Failed to log trade: {e}")


def send_telegram_message(message):
    """
    Send a message to a configured Telegram chat using a bot.

    Args:
        message (str): The message text to send.
    """
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        logging.error("Telegram bot token or chat ID not configured.")
        return

    url = f'https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage'
    payload = {
        'chat_id': TELEGRAM_CHAT_ID,
        'text': message,
        'parse_mode': 'Markdown'
    }

    try:
        response = requests.post(url, data=payload, timeout=10)
        response.raise_for_status()
    except Exception as e:
        logging.error(f"Failed to send Telegram message: {e}")


def log_signal(symbol, signal_type, price, timestamp=None):
    """
    Log a trading signal and send notification.

    Args:
        symbol (str): The trading symbol.
        signal_type (str): The type of signal (e.g., 'BUY', 'SELL').
        price (float): The price where the signal occurred.
        timestamp (datetime, optional): The time of the signal. Uses current time if None.
    """
    if timestamp is None:
        timestamp = datetime.datetime.utcnow()

    message = f"Signal: *{signal_type}* for {symbol} at {price} on {timestamp.isoformat()}"
    send_telegram_message(message)
    log_trade('SIGNAL', symbol, price, 0, signal_type, timestamp)


def log_trade_open(symbol, price, quantity, trade_type, timestamp=None):
    """
    Log and notify about a trade open event.

    Args:
        symbol (str): The trading symbol.
        price (float): The entry price.
        quantity (float): The quantity entered.
        trade_type (str): The type of trade (e.g., 'LONG', 'SHORT').
        timestamp (datetime, optional): The time of the trade opening. Uses current time if None.
    """
    if timestamp is None:
        timestamp = datetime.datetime.utcnow()

    message = f"Trade Opened: {trade_type} {symbol} - Qty: {quantity} at {price} on {timestamp.isoformat()}"
    send_telegram_message(message)
    log_trade('ENTRY', symbol, price, quantity, trade_type, timestamp)


def log_trade_close(symbol, price, quantity, trade_type, profit_loss, timestamp=None):
    """
    Log and notify about a trade close event.

    Args:
        symbol (str): The trading symbol.
        price (float): The exit price.
        quantity (float): The quantity exited.
        trade_type (str): The type of trade (e.g., 'LONG', 'SHORT').
        profit_loss (float): The profit or loss on the trade.
        timestamp (datetime, optional): The time of the trade closing. Uses current time if None.
    """
    if timestamp is None:
        timestamp = datetime.datetime.utcnow()

    message = f"Trade Closed: {trade_type} {symbol} - Qty: {quantity} at {price} on {timestamp.isoformat()} P/L: {profit_loss}"
    send_telegram_message(message)
    log_trade('CLOSE', symbol, price, quantity, trade_type, timestamp)
