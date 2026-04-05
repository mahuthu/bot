"""
risk.py

This module provides functionality for position sizing, leverage setting,
and daily PnL tracking with a daily loss limit stop.
"""

class RiskManager:
    def __init__(self, usdt_balance: float, daily_loss_limit_percent: float):
        """
        Initialize the RiskManager.

        :param usdt_balance: Available USDT balance
        :param daily_loss_limit_percent: Max allowable daily loss as fraction of balance (e.g. 0.05)
        """
        self.starting_balance = usdt_balance
        self.usdt_balance = usdt_balance
        self.position_size_fraction = 0.0
        self.leverage = 1
        self.daily_loss_limit_amount = usdt_balance * daily_loss_limit_percent
        self.daily_pnl = 0.0

    def set_position_size_fraction(self, fraction: float):
        """
        Set the fraction of the USDT balance to be used as position size.

        :param fraction: Fraction (0 < fraction <= 1) of balance to allocate
        """
        if not (0 < fraction <= 1):
            raise ValueError("Position size fraction must be between 0 and 1.")
        self.position_size_fraction = fraction

    def calculate_position_size(self) -> float:
        """
        Calculate the position size based on current USDT balance and fraction.

        :return: Position size in USDT
        """
        return self.usdt_balance * self.position_size_fraction

    def set_leverage(self, leverage: int):
        """
        Set the leverage for trading.

        :param leverage: Leverage multiplier (integer positive value)
        """
        if leverage < 1:
            raise ValueError("Leverage must be at least 1.")
        self.leverage = leverage

    def update_daily_pnl(self, pnl: float):
        """
        Update the daily PnL and check if daily loss limit stop is hit.

        :param pnl: PnL from the latest trade or update
        :return: Boolean indicating if daily loss limit is hit
        """
        self.daily_pnl += pnl
        if self.daily_pnl < -abs(self.daily_loss_limit):
            return True  # Stop trading for the day
        return False

    def is_daily_loss_limit_reached(self) -> bool:
        """
        Check if the daily loss limit has been exceeded based on starting balance.
        """
        return self.daily_pnl < -abs(self.daily_loss_limit_amount)

    def reset_daily_pnl(self):
        """
        Reset daily PnL to zero. This should be called at the start of each trading day.
        """
        self.daily_pnl = 0.0


# Example usage:
# rm = RiskManager(usdt_balance=1000, daily_loss_limit=100)
# rm.set_position_size_fraction(0.1)  # Use 10% of balance per position
# rm.set_leverage(5)  # Set 5x leverage
# size = rm.calculate_position_size()
# print(f"Position size: {size} USDT")
# stop = rm.update_daily_pnl(-110)  # Example loss
# if stop:
#     print("Daily loss limit reached. Stop trading.")
