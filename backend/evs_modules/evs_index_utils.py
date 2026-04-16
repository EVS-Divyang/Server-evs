# -*- coding: utf-8 -*-
"""
Created on Thu Jul 24 12:18:44 2025

@author: rajeev.chahar
"""
import datetime as dt
import pandas as pd
import numpy as np
import math
from bisect import bisect_left
import sys

    
def iterable_to_sql_tuple(iterable):
    """
    Converts an iterable into a string formatted as an SQL tuple.

    This function is useful for generating SQL-compatible strings for use in
    `IN` clauses. String elements are wrapped in single quotes, while other
    types are converted to strings as-is.

    Parameters:
        iterable (Iterable): A list, tuple, set, or any iterable containing elements
                             to be formatted into an SQL tuple.

    Returns:
        str: A string representing the iterable as an SQL tuple.

    Example:
        >>> iterable_to_sql_tuple(['apple', 42, 'banana'])
        "('apple',42,'banana')"
    """
    iterable_str = ','.join(f"'{str(item)}'" if isinstance(item, str) else item for item in iterable)
    
    return f"({iterable_str})"


def df_to_dict(df):
    """
    Converts a pandas DataFrame to a dictionary, ensuring that all datetime columns
    are first converted to string format to avoid serialization issues.

    Parameters:
        df (pandas.DataFrame): The input DataFrame which may contain datetime columns.

    Returns:
        dict: A dictionary representation of the DataFrame with datetime columns as strings.
    """
    datetime_cols = df.select_dtypes(include=['datetime64[ns]']).columns
    df[datetime_cols] = df[datetime_cols].astype(str)
    return df.to_dict()


def dict_to_df(_dict):
    """
    Converts a dictionary to a pandas DataFrame and attempts to parse object-type columns
    as datetime where possible.

    Parameters:
        _dict (dict): A dictionary where keys are column names and values are lists of column data.

    Returns:
        pandas.DataFrame: A DataFrame constructed from the dictionary, with object columns
                          converted to datetime format when possible.
    """
    df = pd.DataFrame(_dict)
    for col in df.select_dtypes(include=['object']).columns:
        try:
            df[col] = pd.to_datetime(df[col])
        except:
            pass
    return df


def calc_alpha(half_life, round_result=True, dp_precision=6):
    """
    Calculate the smoothing factor (alpha) for exponential moving averages based on the given half-life.

    Parameters:
        half_life (float): The half-life period used to compute the decay factor.
        round_result (bool), optional (default=True) : If True, the result is rounded to the specified decimal precision.
        dp_precision (int), optional (default=6) : The number of decimal places to round the result to (only used if round_result is True).
    Returns:
        float : The calculated alpha value.
    """
    alpha = np.round(1 - math.exp(math.log(0.5) / half_life), dp_precision) if round_result else 1 - math.exp(math.log(0.5) / half_life)
    return alpha


def build_sql_LIKE_clause(iterable, col_name):
    """
    Build a SQL WHERE clause with multiple LIKE conditions joined by OR.

    Parameters:
        iterable (Iterable): A list, tuple, set, or any iterable containing string elements (e.g., ['FV%', 'TY%']).
        col_name (str): column name of the SQL table on which LIKE clause will be applied.

    Returns:
        str: WHERE clause
    """
    like_clauses = [f"{col_name} LIKE '%{item}%'" for item in iterable]

    where_clause = " OR ".join(like_clauses)
    
    return where_clause


def get_adjacent_nodes(target, nodes, allow_exact_matches=True):
    """
    Find the two closest nodes (lower and upper) that bracket the target value.

    Behavior:
        - If target < min(nodes): returns (min, min)
        - If target > max(nodes): returns (max, max)
        - If target is exactly in nodes:
            * If allow_exact_match is False: returns (target, target)
            * If allow_exact_match is True: returns neighbors around the match
              - At boundaries, returns the available neighbor:
                - First element: (nodes[0], nodes[1]) if len(nodes) > 1 else (nodes[0], nodes[0])
                - Last element: (nodes[-2], nodes[-1]) if len(nodes) > 1 else (nodes[-1], nodes[-1])
        - Otherwise: returns nearest neighbors (floor, ceiling)

    Parameters:
        target : The value to bracket (must be comparable to elements in `nodes`).
        nodes (Sequence): A non-empty sequence of comparable items.
        allow_exact_match (bool, default=True): If True, exact matches return left and right neighbors.
                                                If False, exact matches return (target, target).

    Returns:
        Tuple: (lower, upper) such that lower <= target <= upper, drawn from `nodes`.

    Raises:
        ValueError: If `nodes` is empty.

    Notes:
        - The input sequence is sorted internally to ensure correct ordering.
        - Useful for interpolation or finding bounding values in a sorted set.
        - For duplicate values equal to `target`, the left neighbor is taken as `nodes[i-1]`
          and the right neighbor as `nodes[i+1]` (if available).
    """
    if not nodes:
        raise ValueError("`nodes` must be a non-empty sequence.")

    nodes = sorted(nodes)
    i = bisect_left(nodes, target)

    # Below minimum
    if i == 0:
        # exact match at first element?
        if nodes[0] == target and allow_exact_matches:
            if len(nodes) > 1:
                return nodes[0], nodes[1]
            else:
                return nodes[0], nodes[0]
        return nodes[0], nodes[0]

    # Above maximum
    if i == len(nodes):
        # no exact match; above max => clamp
        return nodes[-1], nodes[-1]

    # Exact match in the interior (or possibly among duplicates)
    if nodes[i] == target:
        if allow_exact_matches:
            # Prefer neighbors around i; handle right boundary carefully
            left = nodes[i - 1]
            right = nodes[i + 1] if i + 1 < len(nodes) else nodes[i]
            # If i was the last index (shouldn't happen due to previous check), fall back
            return left, right
        else:
            return nodes[i], nodes[i]

    # Non-exact match: nearest neighbors
    return nodes[i - 1], nodes[i]


def validate_monotone_sorted(sequence_name, sequence):
    if not sequence:
        raise ValueError(f"{sequence_name} must be a non-empty sequence.")
    if any(sequence[i] >= sequence[i+1] for i in range(len(sequence)-1)):
        raise ValueError(f"{sequence_name} must be strictly increasing and sorted. Got: {sequence}")


def lagrange_quadratic(x, xs, ys):
    """
    Evaluate quadratic Lagrange interpolation through three points (x_i, y_i).

    Parameters:
        x (float): Target x where interpolation is evaluated.
        xs (list[float]): Three distinct x-nodes [x0, x1, x2].
        ys (list[float]): Corresponding y-values [y0, y1, y2].

    Returns:
        float: Interpolated value at x.

    Raises:
        ValueError
            If xs/ys do not have exactly three elements or xs contain duplicates.
        ZeroDivisionError
            If nodes are coincident causing degenerate basis.
    """
    if len(xs) != 3 or len(ys) != 3:
        raise ValueError("Quadratic Lagrange requires exactly three points.")
    if len(set(xs)) != 3:
        raise ValueError("Quadratic Lagrange points must be distinct.")

    def L(k, x_):
        denom = (xs[k] - xs[(k+1) % 3]) * (xs[k] - xs[(k+2) % 3])
        if denom == 0:
            raise ZeroDivisionError("Degenerate Lagrange basis due to coincident x nodes.")
        return ((x_ - xs[(k+1) % 3]) * (x_ - xs[(k+2) % 3])) / denom

    return ys[0] * L(0, x) + ys[1] * L(1, x) + ys[2] * L(2, x)



def newton_raphson_minimizer(f, f_grad=None, f_hess=None, x0=0.0, tol=1e-8, max_iter=100):
    """
    Perform 1D Newton–Raphson minimization of a scalar function.

    This function finds a local minimum of a one-dimensional function using the
    Newton–Raphson update rule:

        x_{k+1} = x_k - f'(x_k) / f''(x_k)

    If analytic first and second derivatives (gradient and Hessian) are not 
    provided, the function automatically computes them using central finite 
    differences.

    Parameters:
        f (callable): The objective function. Must accept a single float `x` and return a float.
        f_grad (callable, optional): Function computing the first derivative f'(x). If None, a central finite
                                     difference approximation is used.
        f_hess (callable, optional): Function computing the second derivative f''(x). If None, a central finite
                                     difference approximation is used.
        x0 (float, optional): Initial starting point for the algorithm. Defaults to 0.0.
        tol (float, optional): Convergence tolerance. The algorithm stops when |x_{k+1} - x_k| < tol.
        max_iter (int, optional): Maximum number of Newton iterations allowed.

    Returns:
        x_opt (float): The best estimate of the minimizer.
        f_val (float): The function value evaluated at the minimizer.

    Notes:
        - If the Hessian is extremely small (|f''(x)| < 1e-18), the algorithm falls
          back to a small gradient-descent step to avoid division by zero.
        - If the method fails to converge within `max_iter` iterations, a diagnostic
          message is printed.

    Examples:
        >>> f = lambda x: (x - 2)**2
        >>> newton_raphson_minimizer(f, x0=0.0)
        (2.0, 0.0)

    """

    g = f_grad if f_grad is not None else lambda x, h=1e-7: (f(x+h) - f(x-h)) / (2*h)
    H = f_hess if f_hess is not None else lambda x, h=1e-7: (f(x+h) - 2*f(x) + f(x-h)) / (h*h)

    x = float(x0)

    for _ in range(max_iter):
        gk = g(x)
        Hk = H(x)

        if abs(Hk) < 1e-18:  # avoid division by zero
            step = -gk * 1e-2   # fallback to gradient descent
        else:
            step = -gk / Hk

        x_new = x + step

        if abs(x_new - x) < tol:
            print(f'iterations used: {_}')
            return x_new, f(x_new)

        x = x_new

    print('xxx no solution found xxx')
    print(f'optimizer did not converge in {max_iter} iterations')
    print(f'try re-running optimizer with iterations > {max_iter}')

