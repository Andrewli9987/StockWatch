class PriceFetchError(Exception):
    pass


class PriceFetchTimeoutError(PriceFetchError):
    pass


class PriceParseError(PriceFetchError):
    pass