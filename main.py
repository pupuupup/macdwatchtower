import yfinance as yf
import pandas as pd
import time

# ===== SETTINGS =====

PERIOD = "6mo"
INTERVAL = "1d"
BATCH_SIZE = 25
THREADS = 3

# True = skip latest available candle
# False = include latest available candle
SKIP_LATEST_CANDLE = True

# ===== SYMBOL GROUPS =====

indices = {
    "TDEX.BK": "SET50",
    "EEM": "Emerging Markets",
    "URTH": "Developed Markets"
}

set100_tickers = [
    "AAV.BK","ADVANC.BK","AEONTS.BK","AMATA.BK",
    "AOT.BK","AP.BK","AURA.BK","AWC.BK",
    "BA.BK","BAM.BK","BANPU.BK","BBL.BK",
    "BCH.BK","BCP.BK","BCPG.BK","BDMS.BK",
    "BEM.BK","BGRIM.BK","BH.BK","BJC.BK",
    "BLA.BK","BTG.BK","BTS.BK","CBG.BK",
    "CCET.BK","CENTEL.BK","CHG.BK","CK.BK",
    "COM7.BK","CPALL.BK","CPF.BK","CPN.BK",
    "CRC.BK","DELTA.BK","DOHOME.BK","EA.BK",
    "EGCO.BK","ERW.BK","GLOBAL.BK","GPSC.BK",
    "GULF.BK","GUNKUL.BK","HANA.BK","HMPRO.BK",
    "ICHI.BK","IRPC.BK","ITC.BK","IVL.BK",
    "JAS.BK","JMART.BK","JMT.BK","JTS.BK",
    "KBANK.BK","KCE.BK","KKP.BK","KTB.BK",
    "KTC.BK","LH.BK","M.BK","MBK.BK",
    "MEGA.BK","MINT.BK","MOSHI.BK","MTC.BK",
    "OR.BK","OSP.BK","PLANB.BK","PR9.BK",
    "PRM.BK","PTT.BK","PTTEP.BK","PTTGC.BK",
    "QH.BK","RATCH.BK","RCL.BK","SAWAD.BK",
    "SCB.BK","SCC.BK","SCGP.BK","SIRI.BK",
    "SISB.BK","SJWD.BK","SPALI.BK","SPRC.BK",
    "STA.BK","STGT.BK","TASCO.BK","TCAP.BK",
    "TFG.BK","TIDLOR.BK","TISCO.BK","TLI.BK",
    "TOA.BK","TOP.BK","TRUE.BK","TTB.BK",
    "TU.BK","VGI.BK","WHA.BK","WHAUP.BK"
]

custom_list = [
    "SISB.BK",
    "NETBAY.BK",
    "SAPPE.BK"
]

crypto_pairs = [
    "BTC-USD","ETH-USD","BNB-USD","SOL-USD",
    "XRP-USD","DOGE-USD","ADA-USD","AVAX-USD",
    "LINK-USD","TRX-USD","TAO-USD"
]

commodities = {
    "GC=F": "Gold",
    "SI=F": "Silver",
    "CL=F": "Crude Oil"
}

forex_pairs = [
    "USDTHB=X"
]

relative_pairs = [
    ("EEM", "URTH"),
    ("TDEX.BK", "EEM"),
    ("TDEX.BK", "URTH"),
    ("GC=F", "CL=F"),
    ("LINK-USD", "ETH-USD"),
    ("ETH-USD", "BTC-USD"),
    ("TAO-USD", "ETH-USD")
]

# ===== COLORS =====

RED = "\033[91m"
GREEN = "\033[92m"
GREY = "\033[90m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
RESET = "\033[0m"

# ===== DATA STORAGE =====

price_data = {}
signals = []

# ===== DOWNLOAD DATA =====

def download_all(symbols):

    symbols = list(dict.fromkeys(symbols))
    total = len(symbols)

    print(f"\nDownloading {total} unique symbols...\n")

    for i in range(0, total, BATCH_SIZE):

        batch = symbols[i:i + BATCH_SIZE]

        print(
            f"Downloading {i + 1}-"
            f"{min(i + BATCH_SIZE, total)} / {total}"
        )

        try:

            data = yf.download(
                tickers=batch,
                period=PERIOD,
                interval=INTERVAL,
                group_by="ticker",
                auto_adjust=False,
                multi_level_index=True,
                threads=THREADS,
                progress=False,
                timeout=20
            )

            if data is None or data.empty:
                print(f"{YELLOW}Empty batch{RESET}")
                continue

            for symbol in batch:

                try:

                    if isinstance(
                        data.columns, pd.MultiIndex
                    ):
                        close = data[symbol]["Close"]

                    elif len(batch) == 1:
                        close = data["Close"]

                    else:
                        continue

                    if isinstance(close, pd.DataFrame):
                        close = close.iloc[:, 0]

                    close = pd.to_numeric(
                        close, errors="coerce"
                    ).dropna().sort_index()

                    close = close[
                        ~close.index.duplicated(keep="last")
                    ]

                    if not close.empty:
                        price_data[symbol] = close

                except Exception as e:

                    print(
                        f"{YELLOW}[{symbol}] "
                        f"Data error: {e}{RESET}"
                    )

        except Exception as e:

            print(
                f"{RED}Download error: {e}{RESET}"
            )

        if i + BATCH_SIZE < total:
            time.sleep(1)

    print(
        f"\nDownloaded successfully: "
        f"{len(price_data)}/{total}"
    )

    missing = [
        s for s in symbols
        if s not in price_data
    ]

    if missing:
        print(
            f"{YELLOW}Missing data: "
            f"{', '.join(missing)}{RESET}"
        )


# ===== MACD ZERO-LINE CROSS =====

def macd_cross(close):

    if close is None:
        return "No Data"

    close = close.dropna()

    if SKIP_LATEST_CANDLE:
        close = close.iloc[:-1]

    if len(close) < 35:
        return "Insufficient Data"

    ema12 = close.ewm(
        span=12,
        adjust=False
    ).mean()

    ema26 = close.ewm(
        span=26,
        adjust=False
    ).mean()

    macd = ema12 - ema26

    prev_val = float(macd.iloc[-2])
    last_val = float(macd.iloc[-1])

    if prev_val <= 0 and last_val > 0:
        return "CrossUp"

    elif prev_val >= 0 and last_val < 0:
        return "CrossDown"

    return "None"


# ===== RELATIVE STRENGTH =====

def relative_strength(sym_a, sym_b):

    a = price_data.get(sym_a)
    b = price_data.get(sym_b)

    if a is None or b is None:
        return None

    df = pd.concat(
        [
            a.rename("A"),
            b.rename("B")
        ],
        axis=1,
        join="inner"
    ).dropna()

    df = df[df["B"] != 0]

    if df.empty:
        return None

    return df["A"] / df["B"]


# ===== PRINT STATUS =====

def print_status(label, status):

    if status == "CrossUp":
        color = GREEN
        signals.append((label, status))

    elif status == "CrossDown":
        color = RED
        signals.append((label, status))

    elif status in [
        "No Data",
        "Insufficient Data"
    ]:
        color = YELLOW

    else:
        color = GREY

    print(
        f"{color}[{label}] | {status}{RESET}"
    )


def print_header(title):

    print(f"\n{CYAN}{'=' * 50}")
    print(title)
    print(f"{'=' * 50}{RESET}")


# ===== SCAN FUNCTIONS =====

def scan_symbol(symbol, label=None):

    close = price_data.get(symbol)
    status = macd_cross(close)

    print_status(
        label or symbol,
        status
    )


def scan_ratio(a, b, label=None):

    rs = relative_strength(a, b)
    status = macd_cross(rs)

    print_status(
        label or f"{a}/{b}",
        status
    )


# ===== MAIN =====

def main():

    price_data.clear()
    signals.clear()

    print_header(
        "DAILY MACD ZERO-LINE CROSS SCANNER"
    )

    # Collect all required tickers
    all_symbols = (
        list(indices.keys())
        + set100_tickers
        + custom_list
        + crypto_pairs
        + list(commodities.keys())
        + forex_pairs
    )

    for a, b in relative_pairs:
        all_symbols.extend([a, b])

    # Download each unique ticker once
    download_all(all_symbols)

    if not price_data:
        print(
            f"{RED}No market data downloaded. "
            f"Check Yahoo connection or rate limits."
            f"{RESET}"
        )
        return

    # ===== INDICES =====

    print_header("MARKET INDICES")

    for symbol, name in indices.items():
        scan_symbol(
            symbol,
            f"{name} ({symbol})"
        )

    # ===== THAI STOCKS =====

    print_header("SET100 + CUSTOM STOCKS")

    thai_stocks = list(
        dict.fromkeys(
            set100_tickers + custom_list
        )
    )

    for symbol in thai_stocks:
        scan_symbol(symbol)

    # ===== CRYPTO =====

    print_header("CRYPTO")

    for symbol in crypto_pairs:
        scan_symbol(symbol)

    # ===== COMMODITIES =====

    print_header("COMMODITIES")

    for symbol, name in commodities.items():
        scan_symbol(
            symbol,
            f"{name} ({symbol})"
        )

    # ===== FOREX =====

    print_header("FOREX")

    for symbol in forex_pairs:
        scan_symbol(symbol)

    # ===== THAI RELATIVE STRENGTH =====

    print_header(
        "THAI STOCKS / SET50 RELATIVE STRENGTH"
    )

    for symbol in set100_tickers:

        scan_ratio(
            symbol,
            "TDEX.BK",
            f"{symbol}/SET50"
        )

    # ===== EXTRA RELATIVE STRENGTH =====

    print_header(
        "GLOBAL RELATIVE STRENGTH"
    )

    for a, b in relative_pairs:
        scan_ratio(a, b)

    # ===== SIGNAL SUMMARY =====

    print_header("SIGNAL SUMMARY")

    bullish = [
        label for label, status in signals
        if status == "CrossUp"
    ]

    bearish = [
        label for label, status in signals
        if status == "CrossDown"
    ]

    print(
        f"\n{GREEN}BULLISH CROSS: "
        f"{len(bullish)}{RESET}"
    )

    for label in bullish:
        print(f"{GREEN}  {label}{RESET}")

    print(
        f"\n{RED}BEARISH CROSS: "
        f"{len(bearish)}{RESET}"
    )

    for label in bearish:
        print(f"{RED}  {label}{RESET}")

    if not bullish and not bearish:
        print("No crosses detected.")

    print("\nScan complete.")


if __name__ == "__main__":
    main()

