"""Exceptions raised by holidays-py."""


class HolidaysError(Exception):
    """HolidaysError is the base class of every error holidays-py raises itself."""


class UnsupportedYearError(HolidaysError):
    """UnsupportedYearError means a lookup needed data for a year outside the
    supported range, for example a lunar holiday past the end of the lunar
    calendar tables (lunar years 1900..2100).
    """
