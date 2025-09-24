import logging
import os
import time
from binance.client import Client
from binance.enums import *
from binance.exceptions import BinanceAPIException

# ---------------- Logging ---------------- #
logging.basicConfig(
    filename="trading_bot.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# ---------------- Trading Bot ---------------- #
class TradingBot:
    def __init__(self, api_key, api_secret, testnet=True):
        self.client = Client(api_key, api_secret, testnet=testnet)
        logging.info("Bot initialized in %s mode", "TESTNET" if testnet else "LIVE")

    # --- Account Balance --- #
    def get_balance(self, asset="USDT"):
        try:
            balance = self.client.futures_account_balance()
            for b in balance:
                if b['asset'] == asset:
                    return float(b['balance'])
        except Exception as e:
            logging.error("Balance fetch failed: %s", e)
        return None

    # --- Place Orders --- #
    def place_market_order(self, symbol, side, quantity):
        try:
            order = self.client.futures_create_order(
                symbol=symbol,
                side=side,
                type=ORDER_TYPE_MARKET,
                quantity=quantity
            )
            logging.info("Market order placed: %s", order)
            return order
        except BinanceAPIException as e:
            logging.error("Market order failed: %s", e)
            return None

    def place_limit_order(self, symbol, side, quantity, price):
        try:
            order = self.client.futures_create_order(
                symbol=symbol,
                side=side,
                type=ORDER_TYPE_LIMIT,
                timeInForce=TIME_IN_FORCE_GTC,
                quantity=quantity,
                price=price
            )
            logging.info("Limit order placed: %s", order)
            return order
        except BinanceAPIException as e:
            logging.error("Limit order failed: %s", e)
            return None

    def place_stop_limit(self, symbol, side, quantity, stop_price, limit_price):
        try:
            order = self.client.futures_create_order(
                symbol=symbol,
                side=side,
                type=ORDER_TYPE_STOP_MARKET,
                stopPrice=stop_price,
                quantity=quantity
            )
            logging.info("Stop order placed: %s", order)
            return order
        except BinanceAPIException as e:
            logging.error("Stop-Limit failed: %s", e)
            return None

    def place_oco_order(self, symbol, side, quantity, price, stop_price, stop_limit_price):
        try:
            # OCO is not supported in futures directly; emulate with 2 orders
            limit_order = self.place_limit_order(symbol, side, quantity, price)
            stop_order = self.place_stop_limit(symbol, side, quantity, stop_price, stop_limit_price)
            return {"limit_order": limit_order, "stop_order": stop_order}
        except Exception as e:
            logging.error("OCO emulation failed: %s", e)
            return None

    # --- Bonus Strategies --- #
    def twap_order(self, symbol, side, total_qty, slices, interval_sec):
        """Time Weighted Average Price strategy"""
        qty_per_order = total_qty / slices
        logging.info("Starting TWAP: %s slices of %s", slices, qty_per_order)
        for i in range(slices):
            self.place_market_order(symbol, side, qty_per_order)
            time.sleep(interval_sec)

    def grid_trading(self, symbol, side, base_qty, start_price, step, levels):
        """Grid trading strategy"""
        logging.info("Starting Grid Trading")
        for i in range(levels):
            price = start_price + (i * step if side == SIDE_BUY else -i * step)
            self.place_limit_order(symbol, side, base_qty, round(price, 2))

# ---------------- CLI ---------------- #
def menu():
    print("\n=== Simplified Trading Bot ===")
    print("1. Check Balance")
    print("2. Place Market Order")
    print("3. Place Limit Order")
    print("4. Place Stop-Limit Order")
    print("5. Place OCO Order (emulated)")
    print("6. TWAP Strategy")
    print("7. Grid Trading")
    print("0. Exit")

if __name__ == "__main__":
    API_KEY = os.getenv("BINANCE_API_KEY", "your_api_key_here")
    API_SECRET = os.getenv("BINANCE_API_SECRET", "your_api_secret_here")

    bot = TradingBot(API_KEY, API_SECRET, testnet=True)

    while True:
        menu()
        choice = input("Enter choice: ")

        if choice == "1":
            print("USDT Balance:", bot.get_balance())

        elif choice == "2":
            sym = input("Symbol (e.g. BTCUSDT): ").upper()
            side = input("Side (BUY/SELL): ").upper()
            qty = float(input("Quantity: "))
            bot.place_market_order(sym, side, qty)

        elif choice == "3":
            sym = input("Symbol: ").upper()
            side = input("Side (BUY/SELL): ").upper()
            qty = float(input("Quantity: "))
            price = float(input("Price: "))
            bot.place_limit_order(sym, side, qty, price)

        elif choice == "4":
            sym = input("Symbol: ").upper()
            side = input("Side (BUY/SELL): ").upper()
            qty = float(input("Quantity: "))
            stop = float(input("Stop Price: "))
            limit = float(input("Limit Price: "))
            bot.place_stop_limit(sym, side, qty, stop, limit)

        elif choice == "5":
            sym = input("Symbol: ").upper()
            side = input("Side (BUY/SELL): ").upper()
            qty = float(input("Quantity: "))
            price = float(input("Limit Price: "))
            stop = float(input("Stop Price: "))
            stop_limit = float(input("Stop-Limit Price: "))
            bot.place_oco_order(sym, side, qty, price, stop, stop_limit)

        elif choice == "6":
            sym = input("Symbol: ").upper()
            side = input("Side (BUY/SELL): ").upper()
            qty = float(input("Total Quantity: "))
            slices = int(input("Number of Slices: "))
            interval = int(input("Interval (seconds): "))
            bot.twap_order(sym, side, qty, slices, interval)

        elif choice == "7":
            sym = input("Symbol: ").upper()
            side = input("Side (BUY/SELL): ").upper()
            qty = float(input("Order Quantity: "))
            start_price = float(input("Start Price: "))
            step = float(input("Grid Step: "))
            levels = int(input("Number of Levels: "))
            bot.grid_trading(sym, side, qty, start_price, step, levels)

        elif choice == "0":
            print("Exiting bot...")
            break

        else:
            print("Invalid choice, try again.")