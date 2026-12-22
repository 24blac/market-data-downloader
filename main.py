from datetime import UTC, datetime

from data_downloader import download_asset_sync

# Asset to download
SYMBOL = "frxXAUUSD"

# Historical date range in UTC. END is exclusive for candle opens.
START = int(
    datetime(2026, 12, 21, tzinfo=UTC).timestamp()
)

END = int(
    datetime(2026, 12, 22, tzinfo=UTC).timestamp()
)

if __name__ == "__main__":
    download_asset_sync(symbol=SYMBOL, start=START, end=END)
