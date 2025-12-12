#!/usr/bin/env python3
import argparse
import json
import os
import sys
from dotenv import load_dotenv

from basic_bot import BasicBot
from config import validate_symbol, validate_side, validate_quantity, validate_price, validate_time_in_force
from logger_setup import get_logger, gen_correlation_id, set_log_level

load_dotenv()
logger = get_logger(__name__)


def show_result(result):
    print("\n" + "=" * 50)
    print("Order placed!")
    print("=" * 50)
    print(f"ID: {result.get('order_id')}")
    print(f"Symbol: {result.get('symbol')}")
    print(f"Side: {result.get('side')}")
    print(f"Type: {result.get('type')}")
    print(f"Quantity: {result.get('quantity')}")
    print(f"Filled: {result.get('filled_qty')}")
    print(f"Status: {result.get('status')}")
    
    if result.get('avg_price'):
        print(f"Avg Price: {result.get('avg_price')}")
    
    if result.get('price'):
        print(f"Limit Price: {result.get('price')}")
    
    print(f"Time: {result.get('timestamp')}")
    print("=" * 50)
    print("\nFull response:")
    print(json.dumps(result.get('raw_response', {}), indent=2))
    print("=" * 50 + "\n")


def interactive(bot, dry_run=False, sim=False):
    corr_id = gen_correlation_id()
    logger.info(f"[{corr_id}] Interactive mode")
    
    print("\n" + "=" * 50)
    print("Binance Futures Testnet Bot")
    print("=" * 50)
    print("⚠️  Testnet only")
    print("💡 Min $100 notional (qty × price)")
    print("=" * 50 + "\n")
    
    try:
        # get order details from user
        order_type = input("Order type (market/limit): ").strip().lower()
        if order_type not in ["market", "limit"]:
            print(f"Bad order type: {order_type}")
            return 1
        
        symbol = input("Symbol (e.g. BTCUSDT): ").strip().upper()
        try:
            validate_symbol(symbol)
        except ValueError as e:
            print(f"Error: {e}")
            return 1
        
        side_input = input("Side (buy/sell): ").strip().lower()
        try:
            side = validate_side(side_input)
        except ValueError as e:
            print(f"Error: {e}")
            return 1
        
        qty_input = input("Quantity: ").strip()
        try:
            qty = validate_quantity(qty_input)
        except ValueError as e:
            print(f"Error: {e}")
            return 1
        
        price = None
        tif = "GTC"
        if order_type == "limit":
            price_input = input("Limit price: ").strip()
            try:
                price = validate_price(price_input)
            except ValueError as e:
                print(f"Error: {e}")
                return 1
            
            tif_input = input("Time in force (GTC/IOC/FOK) [GTC]: ").strip().upper()
            if tif_input:
                try:
                    tif = validate_time_in_force(tif_input)
                except ValueError as e:
                    print(f"Error: {e}")
                    return 1
        
        # place order
        print(f"\n{order_type.upper()}: {symbol} {side} {qty}" + 
              (f" @ {price}" if price else ""))
        
        if dry_run:
            print("\n[DRY RUN - not sending]")
            payload = {
                "symbol": symbol,
                "side": side,
                "type": order_type.upper(),
                "quantity": qty,
            }
            if price:
                payload["price"] = price
                payload["timeInForce"] = tif
            print(json.dumps(payload, indent=2))
            return 0
        
        if order_type == "market":
            result = bot.place_market_order(
                symbol=symbol,
                side=side,
                quantity=qty,
                correlation_id=corr_id,
                simulate_fill=sim
            )
        else:
            result = bot.place_limit_order(
                symbol=symbol,
                side=side,
                quantity=qty,
                price=price,
                time_in_force=tif,
                correlation_id=corr_id,
                simulate_fill=sim
            )
        
        if sim:
            print("\n[SIMULATED]")
        
        show_result(result)
        return 0
        
    except KeyboardInterrupt:
        print("\n\nCancelled")
        logger.info(f"[{corr_id}] User cancelled")
        return 1
    except Exception as e:
        print(f"\nError: {e}")
        logger.error(f"[{corr_id}] Error: {e}", exc_info=True)
        return 1


def cli(bot, order_type, symbol, side, qty, price=None, tif="GTC", 
        dry_run=False, sim=False):
    corr_id = gen_correlation_id()
    logger.info(f"[{corr_id}] CLI mode: {order_type} {symbol} {side} {qty}")
    
    try:
        validate_symbol(symbol)
        side = validate_side(side)
        
        if order_type == "limit" and not price:
            raise ValueError("Price required for limit orders")
        
        print(f"\n{order_type.upper()}: {symbol} {side} {qty}" + 
              (f" @ {price}" if price else ""))
        
        if dry_run:
            print("\n[DRY RUN - not sending]")
            payload = {
                "symbol": symbol,
                "side": side,
                "type": order_type.upper(),
                "quantity": qty,
            }
            if price:
                payload["price"] = price
                payload["timeInForce"] = tif
            print(json.dumps(payload, indent=2))
            return 0
        
        if order_type == "market":
            result = bot.place_market_order(
                symbol=symbol,
                side=side,
                quantity=qty,
                correlation_id=corr_id,
                simulate_fill=sim
            )
        else:
            result = bot.place_limit_order(
                symbol=symbol,
                side=side,
                quantity=qty,
                price=price,
                time_in_force=tif,
                correlation_id=corr_id,
                simulate_fill=sim
            )
        
        if sim:
            print("\n[SIMULATED]")
        
        show_result(result)
        return 0
        
    except ValueError as e:
        print(f"\nValidation error: {e}")
        logger.error(f"[{corr_id}] Validation: {e}")
        return 1
    except Exception as e:
        print(f"\nError: {e}")
        logger.error(f"[{corr_id}] Error: {e}", exc_info=True)
        return 1


def main():
    parser = argparse.ArgumentParser(
        description="Binance Futures Testnet Bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python bot.py
  python bot.py --type market --symbol BTCUSDT --side buy --quantity 0.003
  python bot.py --type limit --symbol ETHUSDT --side sell --quantity 0.05 --price 2200
  python bot.py --type market --symbol BTCUSDT --side buy --quantity 0.003 --dry-run
        """
    )
    
    parser.add_argument("--type", dest="order_type", choices=["market", "limit"])
    parser.add_argument("--symbol")
    parser.add_argument("--side", choices=["buy", "sell", "BUY", "SELL"])
    parser.add_argument("--quantity", type=str)
    parser.add_argument("--price", type=str)
    parser.add_argument("--tif", "--time-in-force", dest="tif",
                        default="GTC", choices=["GTC", "IOC", "FOK"])
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--simulate-fill", action="store_true")
    parser.add_argument("--log-level", choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                        default="INFO")
    
    args = parser.parse_args()
    
    set_log_level(args.log_level)
    
    # check for API keys
    api_key = os.getenv("BINANCE_API_KEY")
    api_secret = os.getenv("BINANCE_SECRET_KEY")
    
    if not api_key or not api_secret:
        print("Missing API credentials!")
        print("Set BINANCE_API_KEY and BINANCE_SECRET_KEY in .env file")
        return 1
    
    # init bot
    try:
        bot = BasicBot(api_key=api_key, api_secret=api_secret, testnet=True)
        logger.info("Bot ready")
    except Exception as e:
        print(f"Can't init bot: {e}")
        logger.error(f"Init failed: {e}", exc_info=True)
        return 1
    
    # check if using CLI or interactive mode
    if args.order_type and args.symbol and args.side and args.quantity:
        try:
            qty = validate_quantity(args.quantity)
            price = validate_price(args.price) if args.price else None
            
            return cli(
                bot=bot,
                order_type=args.order_type,
                symbol=args.symbol.upper(),
                side=args.side.lower(),
                qty=qty,
                price=price,
                tif=args.tif,
                dry_run=args.dry_run,
                sim=args.simulate_fill
            )
        except ValueError as e:
            print(f"\nValidation error: {e}")
            return 1
    elif any([args.order_type, args.symbol, args.side, args.quantity]):
        print("Missing required args: --type, --symbol, --side, --quantity")
        print("For limit orders also need: --price")
        print("Run without args for interactive mode, or -h for help")
        return 1
    else:
        return interactive(bot, dry_run=args.dry_run, sim=args.simulate_fill)


if __name__ == "__main__":
    sys.exit(main())
