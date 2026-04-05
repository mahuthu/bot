"""
Executor module for Binance Futures TESTNET interaction.
This module handles market orders (LONG/SHORT) and places stop-loss & take-profit orders immediately after entry.
Handles API errors with auto reconnect and fits order precision automatically.
"""
import time
import pandas as pd
from binance.client import Client
from binance.exceptions import BinanceAPIException
import logging
from decimal import Decimal, ROUND_DOWN
import config

# Setup logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BinanceFuturesExecutor:
    def __init__(self, api_key, api_secret):
        # Create client with testnet endpoint
        self.client = Client(api_key, api_secret, testnet=True)
        self.client.FUTURES_URL = 'https://testnet.binancefuture.com/fapi'

        # Default retry parameters
        self.max_retries = 5
        self.retry_delay = 1  # seconds

    def _retry_api_call(self, func, *args, **kwargs):
        '''Retry api call on failure with exponential backoff.'''
        attempts = 0
        while attempts < self.max_retries:
            try:
                return func(*args, **kwargs)
            except BinanceAPIException as e:
                attempts += 1
                logger.warning(f"BinanceAPIException on attempt {attempts}: {e}")
                time.sleep(self.retry_delay * attempts)
        raise RuntimeError(f"API call failed after {self.max_retries} retries")

    def _get_precision(self, symbol):
        '''Fetch tick size and step size for price and quantity precision.'''
        info = self._retry_api_call(self.client.futures_exchange_info)
        for s in info['symbols']:
            if s['symbol'] == symbol:
                for f in s['filters']:
                    if f['filterType'] == 'PRICE_FILTER':
                        price_tick = float(f['tickSize'])
                    if f['filterType'] == 'LOT_SIZE':
                        qty_tick = float(f['stepSize'])
                return price_tick, qty_tick
        raise ValueError(f"Symbol {symbol} not found")

    def _round_down(self, value, tick):
        '''Round down value to the tick precision.'''
        return float((Decimal(value) // Decimal(tick)) * Decimal(tick))

    def get_current_price(self, symbol=None):
        '''Fetch the current market price for a symbol.'''
        symbol = symbol or config.SYMBOL
        ticker = self._retry_api_call(self.client.futures_symbol_ticker, symbol=symbol)
        return float(ticker['price'])

    def get_balance(self, asset='USDT'):
        '''Fetch the current account balance for a specific asset.'''
        account = self._retry_api_call(self.client.futures_account)
        for asset_info in account['assets']:
            if asset_info['asset'] == asset:
                return float(asset_info['walletBalance'])
        return 0.0

    def get_historical_data(self, symbol=None, interval=None, limit=100):
        '''Fetch historical klines and return as a pandas DataFrame.'''
        symbol = symbol or config.SYMBOL
        interval = interval or config.TIMEFRAME
        klines = self._retry_api_call(self.client.futures_klines, symbol=symbol, interval=interval, limit=limit)

        df = pd.DataFrame(klines, columns=[
            'timestamp', 'open', 'high', 'low', 'close', 'volume',
            'close_time', 'quote_asset_volume', 'number_of_trades',
            'taker_buy_base_asset_volume', 'taker_buy_quote_asset_volume', 'ignore'
        ])
        # Convert price and volume columns to float for calculations
        for col in ['open', 'high', 'low', 'close', 'volume']:
            df[col] = df[col].astype(float)
        return df

    def place_market_order(self, symbol, side, quantity, stop_loss=None, take_profit=None):
        '''Places market order LONG/SHORT and optional stop-loss and take-profit.'''
        price_tick, qty_tick = self._get_precision(symbol)
        quantity = self._round_down(quantity, qty_tick)

        logger.info(f"Placing market order: {symbol} {side} qty={quantity}")
        order = self._retry_api_call(self.client.futures_create_order,
                                      symbol=symbol,
                                      side=side,
                                      type='MARKET',
                                      quantity=quantity)

        fills = order.get('fills')
        entry_price = float(fills[0]['price']) if fills else None

        if stop_loss or take_profit:
            self.place_sl_tp_orders(symbol, side, quantity, entry_price, stop_loss, take_profit, price_tick, qty_tick)

        return order

    def place_sl_tp_orders(self, symbol, side, quantity, entry_price, stop_loss, take_profit, price_tick, qty_tick):
        '''Place stop-loss and take-profit orders on opposite side.'''
        opposite_side = 'SELL' if side == 'BUY' else 'BUY'

        if stop_loss:
            stop_loss_price = self._round_down(stop_loss, price_tick)
            try:
                self._retry_api_call(self.client.futures_create_order,
                                     symbol=symbol, side=opposite_side, type='STOP_MARKET',
                                     stopPrice=stop_loss_price, closePosition=True, quantity=quantity)
            except BinanceAPIException as e:
                logger.error(f"Error placing stop loss order: {e}")

        if take_profit:
            take_profit_price = self._round_down(take_profit, price_tick)
            try:
                self._retry_api_call(self.client.futures_create_order,
                                     symbol=symbol, side=opposite_side, type='TAKE_PROFIT_MARKET',
                                     stopPrice=take_profit_price, closePosition=True, quantity=quantity)
            except BinanceAPIException as e:
                logger.error(f"Error placing take profit order: {e}")

    def open_position(self, signal, price, quantity):
        '''Convenience method to open a position based on signal.'''
        side = 'BUY' if signal == 'LONG' else 'SELL'

        # Calculate SL/TP prices based on config percentages
        sl_pct = config.STOP_LOSS_PERCENTAGE
        tp_pct = config.TAKE_PROFIT_PERCENTAGE

        if signal == 'LONG':
            stop_loss = price * (1 - sl_pct)
            take_profit = price * (1 + tp_pct)
        else:
            stop_loss = price * (1 + sl_pct)
            take_profit = price * (1 - tp_pct)

        return self.place_market_order(config.SYMBOL, side, quantity, stop_loss, take_profit)

    def close_position(self, position, price):
        '''Close an existing position by placing an opposite market order.'''
        # In a real bot, we'd extract quantity from the position object
        # For this implementation, we'll fetch current position size from Binance
        symbol = config.SYMBOL
        pos_info = self._retry_api_call(self.client.futures_position_information, symbol=symbol)
        for p in pos_info:
            if float(p['positionAmt']) != 0:
                qty = abs(float(p['positionAmt']))
                side = 'SELL' if float(p['positionAmt']) > 0 else 'BUY'
                return self.place_market_order(symbol, side, qty)
        return None

    def modify_stop_loss(self, symbol, new_stop_price):
        '''Cancel existing stop-loss and place a new one (for trailing stops).'''
        # First, we need to cancel the old STOP_MARKET order
        open_orders = self._retry_api_call(self.client.futures_get_open_orders, symbol=symbol)
        for order in open_orders:
            if order['type'] == 'STOP_MARKET':
                self._retry_api_call(self.client.futures_cancel_order, symbol=symbol, orderId=order['orderId'])

        # Now place the new stop loss
        # We need the current position size to set the correct quantity
        pos_info = self._retry_api_call(self.client.futures_position_information, symbol=symbol)
        for p in pos_info:
            if float(p['positionAmt']) != 0:
                qty = abs(float(p['positionAmt']))
                side = 'SELL' if float(p['positionAmt']) > 0 else 'BUY'

                price_tick, qty_tick = self._get_precision(symbol)
                rounded_stop = self._round_down(new_stop_price, price_tick)

                return self._retry_api_call(self.client.futures_create_order,
                                         symbol=symbol, side=side, type='STOP_MARKET',
                                         stopPrice=rounded_stop, closePosition=True, quantity=qty)
        return None

    def disconnect(self):
        logger.info("Disconnecting from Binance API...")
