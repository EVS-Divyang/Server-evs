# -*- coding: utf-8 -*-
"""
Created on Tue Apr 15 23:20:59 2025

@author: rajeev.chahar
"""
from datetime import datetime,timedelta
from pandas.tseries.offsets import BDay,CustomBusinessDay,DateOffset
import pandas as pd
import numpy as np
import math


def fetch_dates_between(start_date, end_date, target_date):
    """
    Find all occurrences of a specific date (e.g., 31-Dec, 15-Aug) between two input dates

    Parameters:
        start_date (str): The start date in the format 'YYYY-MM-DD'
        end_date (str): The end date in the format 'YYYY-MM-DD'
        target_date (str): The target date in the format 'DD-MMM' e.g., "31-Dec" 

    Returns:
        target_dates_list (list): A list of strings representing the target dates in the format 'YYYY-MM-DD' that fall between the start and end dates
    """
    # Convert input strings to datetime objects
    start_date = datetime.strptime(start_date, "%Y-%m-%d")
    end_date = datetime.strptime(end_date, "%Y-%m-%d")
    target_date = datetime.strptime(target_date, "%d-%b")
    
    # Initialize an empty list to store the target dates
    target_dates_list = []
    
    # Iterate through each year between start_date and end_date
    current_year = start_date.year
    while current_year <= end_date.year:
        target_date = datetime(current_year, target_date.month, target_date.day)
        if start_date <= target_date <= end_date:
            target_dates_list.append(target_date.strftime("%Y-%m-%d"))
        
        current_year += 1
    
    return target_dates_list


def create_holiday_friday(date):
    '''
    Find 3rd friday of the month
    
    Parameters:
        date (str/datetime) : Input date for which 3rd friday of the month has to be calculated

    Returns:
        3rd friday of the month

    '''
    
    first_day = date.replace(day=1).weekday()
    offset = (4-first_day) % 7 + 15
    return date.replace(day=offset)


def nth_weekday_of_month(date, weekday, n):
    '''
    Find the nth occurrence of a specific weekday in the month of the given date.

    Parameters:
        date (datetime): A date within the target month.
        weekday (str): Target weekday (Mon, ..., Sun).
        n (int): The occurrence number (e.g., 3 for third Friday).

    Returns:
        datetime: The date of the nth weekday in the month.
    '''
    weekday_mapping = {'Mon':0,'Tue':1,'Wed':2,'Thu':3,'Fri':4,'Sat':5,'Sun':6}
    weekday_int = weekday_mapping[weekday]
    
    # Start from the first day of the month
    first_day = date.replace(day=1)
    first_weekday = first_day.weekday()

    # Calculate the offset to the first occurrence of the target weekday
    days_until_weekday = (weekday_int - first_weekday + 7) % 7
    first_occurrence = first_day + timedelta(days=days_until_weekday)

    # Add 7 days for each additional occurrence
    nth_occurrence = first_occurrence + timedelta(weeks=n-1)

    # Ensure the result is still in the same month
    if nth_occurrence.month != date.month:
        raise ValueError(f"The {n}th occurrence of {weekday} does not exist in this month.")

    return nth_occurrence


def months_in_term(term):
    """
    Convert a term string representing a duration into the equivalent number of months.

    The term should include a numeric value followed by a unit indicator:
    - 'M' or 'MO' for months (e.g., '6M' or '12MO')
    - 'Y' or 'YR' for years (e.g., '1Y' or '2YR')

    Examples:
        months_in_term('6M')   -> 6.0
        months_in_term('2YR')  -> 24.0

    Parameters:
        term (str): A string representing the term duration, including a number and a unit.

    Returns:
        float: The duration converted to months.

    Raises:
        ValueError: If the term does not contain a valid unit indicator ('M', 'MO', 'Y', 'YR').
    """
    if any(x in term for x in ('M', 'MO')):
        return float(''.join(filter(str.isdigit, term)))
    elif any(x in term for x in ('Y', 'YR')):
        return float(''.join(filter(str.isdigit, term))) * 12
    else:
        raise ValueError("Term must be any of --> ['M','MO','Y','YR']")



def modified_following_convention(date, term, cdr=None, following=True):
    """
    Apply the **modified following** business day convention to a given date and term.

    This function takes a start `date`, adds a `term` (in months), and adjusts the
    resulting `modified_date` to a valid business day using the provided business day
    calendar `cdr`. Under the **modified following** convention, if rolling forward to the
    next business day changes the month, the date is rolled backward to the previous
    business day in the original month.

    If `following=False`, the function simply returns `date + term months` without any
    business day adjustments.

    Parameters:
        date (datetime): The starting date to be adjusted.
        term (str|int): The number of months to add.
        cdr (pandas.tseries.offsets.CustomBusinessDay, optional): A custom business day calendar used to
                                                                  roll dates forward/backward.
        following (bool, default True): Whether to apply the **following** roll logic.

    Returns:
        datetime: The adjusted date according to the modified following convention. If an error occurs during
                  processing, returns `numpy.datetime64('NaT')`.

    Raises:
        ValueError: Propagated from `months_in_term` if `term` is a malformed string.
    """
    if cdr is None:
        cdr = CustomBusinessDay()
    if isinstance(term, str):
        term = months_in_term(term)
    elif isinstance(term, int):
        term = term
    try:
        offset = DateOffset(months=term)
        month = (date.month + term) % 12
        month = 12 if (month == 0) else month
        modified_date = date + offset
        if following:
            modified_forward_date = cdr.rollforward(modified_date)
            modified_backward_date = cdr.rollback(modified_date)
            modified_date = (
                modified_backward_date
                if modified_forward_date.month != month
                else modified_forward_date
            )
            return modified_date
        else:
            return modified_date
    except:
        return np.datetime64('NaT')


def to_pd_timestamp(date):
    """Normalize date-like input to pd.Timestamp."""
    if isinstance(date, pd.Timestamp):
        return date
    return pd.Timestamp(date)


def calc_weighted_calendar_coefficient(start_date, end_date, trading_day_weight, holiday_weight, holidays):
    """
    Calculate a calendar-based weighting coefficient for time interpolation.

    This function computes:
      - Actual calendar days between start_date and end_date
      - Trading days (business days Mon–Fri, excluding supplied holidays)
      - Holiday/non-business days
      - Weighted days using weights for trading and holiday days
      - A coefficient defined as sqrt(actual_days / weighted_days)

    The coefficient is useful for calendar-weighted interpolations
    (e.g., volatility surfaces, carry-adjusted time scaling).

    Parameters:
        start_date (str | pd.Timestamp): Start date for the period.
        end_date (str | pd.Timestamp): End date for the period (must be >= start_date).
        trading_day_weight (float): Weight applied to business days. Must be positive.
        holiday_weight (float): Weight applied to non-business days. Must be positive.
        holidays (list): List of holiday dates (str or pd.Timestamp) to exclude from trading days.

    Returns:
        dict: {
               'actual_days': float,
               'trading_days': float,
               'holiday_days': float,
               'weighted_days': float,
               'coefficient': float
              }

    Raises:
        ValueError: If end_date < start_date, any weight <= 0, or weighted_days <= 0.

    Notes:
        - If start_date == end_date, returns coefficient = 1.0 by convention and zero counts.
        - Uses numpy.busday_count for accurate business-day calculation with optional custom holidays.
    """
    # --- Normalize inputs ---
    start = to_pd_timestamp(start_date).normalize()
    end = to_pd_timestamp(end_date).normalize()

    # --- Validate dates and weights ---
    if end < start:
        raise ValueError(f"end_date ({end}) must be >= start_date ({start}).")
    if trading_day_weight <= 0 or holiday_weight <= 0:
        raise ValueError("trading_day_weight and holiday_weight must be positive.")

    # --- Compute actual days ---
    actual_days = (end - start).days
    if actual_days == 0:
        # Same-day: define coefficient as 1.0 by convention
        return {
            "actual_days": 0.0,
            "trading_days": 0.0,
            "holiday_days": 0.0,
            "weighted_days": 0.0,
            "coefficient": 1.0,
        }

    # --- Prepare holidays for numpy.busday_count (end is exclusive) ---
    holidays_np = (
        np.array([np.datetime64(to_pd_timestamp(h).date()) for h in holidays], dtype="datetime64[D]")
        if holidays else None
    )

    # --- Trading vs holiday days ---
    trading_days = float(np.busday_count(start.date(), end.date(), holidays=holidays_np))  # Mon–Fri baseline
    holiday_days = float(actual_days - trading_days)

    # --- Weighted days and coefficient ---
    weighted_days = (trading_days * trading_day_weight) + (holiday_days * holiday_weight)
    if weighted_days <= 0:
        raise ValueError(
            f"Weighted days must be positive. Got weighted_days={weighted_days} "
            f"(trading_days={trading_days}, holiday_days={holiday_days}, "
            f"trading_day_weight={trading_day_weight}, holiday_weight={holiday_weight})."
        )

    coefficient = math.sqrt(actual_days / weighted_days)

    return {
        "actual_days": float(actual_days),
        "trading_days": trading_days,
        "holiday_days": holiday_days,
        "weighted_days": weighted_days,
        "coefficient": coefficient,
    }


def generate_swap_payment_dates(start_date, swap_tenor, payment_freq,
                                include_start=True, include_end=True, cdr=None):
    """
    Generate a schedule of swap payment dates based on tenor and payment frequency.

    The function builds a list of payment dates starting from the swap
    effective date, advancing by the specified payment frequency, and applying
    the Modified Following business‑day convention.

    Parameters:
    start_date (datetime.date): Swap start (effective) date.
    swap_tenor : str): Swap tenor (e.g. '5Y', '18M'), convertible to months via `months_in_term`.
    payment_freq (str): Payment frequency. One of --> {'monthly', 'quarterly', 'semi-annual', 'semiannual', 'annual', 'yearly'}.
    include_start (bool, optional): If True, include the start_date in the returned schedule.
                                    If False, the start_date will be removed (typical for payment schedules).
    include_end (bool, optional): Placeholder for compatibility with other schedule generators.
                                  Currently not used explicitly; the maturity date is always included via tenor expansion.
    cdr (object, optional): Calendar / date‑roll object used by `modified_following_convention` for business‑day adjustments.

    Returns:
    list[datetime.date]: Ordered list of swap payment dates adjusted using the Modified Following convention.

    Raises:
    ValueError : If `payment_freq` is not a supported frequency string.

    Notes:
        - Payment dates are generated by stepping forward in fixed month increments
          from the swap start date.
        - End‑of‑month behavior and business‑day adjustment are delegated to
          `modified_following_convention`.
        - No stub logic (front/back) is explicitly handled here.
    """
    swap_tenor_months = months_in_term(swap_tenor)
    freq_map = {
        'monthly': 1,
        'quarterly': 3,
        'semi-annual': 6,
        'semiannual': 6,
        'annual': 12,
        'yearly': 12
    }

    payment_freq = payment_freq.strip().lower()
    if payment_freq not in freq_map:
        raise ValueError(
            "payment_freq must be one of: "
            "'monthly', 'quarterly', 'semi-annual', 'annual'"
        )

    step = freq_map[payment_freq]

    payment_dates = [
        modified_following_convention(start_date, step * _offset, cdr)
        for _offset in range(int(swap_tenor_months / step) + 1)
    ]

    if not include_start:
        payment_dates.remove(start_date)

    return payment_dates

