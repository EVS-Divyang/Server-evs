# -*- coding: utf-8 -*-
"""
Created on Wed Apr  2 12:49:55 2025

@author: rajeev.chahar
"""
import pandas as pd
import numpy as np
import math
from scipy.stats import norm
from scipy.optimize import brentq
#from evs_db_connector import DatabaseManager
from evs_modules.evs_datetime_utils import fetch_dates_between
from pandas.tseries.offsets import BDay, CustomBusinessDay
        

class BlackScholes:
    """
    A class to represent the Black-Scholes model for option pricing

    Parameters:
        S (float): Current stock price
        K (float): Strike price
        T (float): Time to maturity (in years)
        r (float): Risk-free interest rate
        sigma (float): Volatility of the underlying stock
        # option_type (str): Type of the option ('call' or 'put')
        # calc_type (str, optional): Type of methodology to be used for calculations
    """

    def __init__(self, S:float=100, K:float=100, T:float=1, r:float=0, CF:float=0, sigma:float=0.01) -> None:
        self.S = S
        self.K = K
        self.T = T
        self.r = r
        self.CF = CF
        self.sigma = sigma

    def d1(self) -> float:
        """Calculate d1 used in various option pricing formulas"""
        return (math.log(self.S / self.K) + (self.r + 0.5 * self.sigma ** 2) * self.T) / (self.sigma * math.sqrt(self.T))
        
    def d2(self) -> float:
        """Calculate d2 used in various option pricing formulas"""
        return self.d1() - self.sigma * math.sqrt(self.T)

    def price(self, option_type:str='call', calc_type='default') -> float:
        """
        Calculate the price of a call or put option

        Parameters:
            option_type (str): Type of the option ('call' or 'put')
            calc_type (str, optional): Type of methodology to be used for calculations

        Returns:
            Price of the option (float)
        """
        if calc_type == 'default':
            if option_type.lower() in ['call','c']:
                return (1/self.CF)*(self.S * norm.cdf(self.d1()) - self.K * math.exp(-self.r * self.T) * norm.cdf(self.d2()))
            elif option_type.lower() in ['put','p']:
                return (1/self.CF)*(self.K * math.exp(-self.r * self.T) * norm.cdf(-self.d2()) - self.S * norm.cdf(-self.d1()))
            else:
                raise ValueError("Invalid option type. Use 'call' or 'put'")
        
        # Flexibility to add custom methods:
        elif calc_type == 'custom_1': # <-- write the name of the custom method here
            pass
            return None

    def delta(self, option_type:str='call', calc_type='default') -> float:
        """
        Calculate the delta of a call or put option

        Parameters:
            option_type (str): Type of the option ('call' or 'put')
            calc_type (str, optional): Type of methodology to be used for calculations

        Returns:
            Delta of the option (float)
        """
        if option_type.lower() in ['call','c']:
            return norm.cdf(self.d1())* math.exp(-self.r * self.T)
        elif option_type.lower() in ['put','p']:
            
            return -norm.cdf(-self.d1())* math.exp(-self.r * self.T)
        else:
            raise ValueError("Invalid option type. Use 'call' or 'put'")

    def gamma(self, calc_type='default') -> float:
        """
        Calculate the gamma of the option

        Returns:
            Gamma of the option (float)
        """
        return norm.pdf(self.d1()) / (self.S * self.sigma * math.sqrt(self.T))

    def theta(self, option_type:str='call', calc_type='default') -> float:
        """
        Calculate the theta of a call or put option

        Parameters:
            option_type (str): Type of the option ('call' or 'put')

        Returns:
            Theta of the option (float)
        """
        term1 = -self.S * norm.pdf(self.d1()) * self.sigma / (2 * math.sqrt(self.T))
        if option_type.lower() in ['call','c']:
            term2 = self.r * self.K * math.exp(-self.r * self.T) * norm.cdf(self.d2())
            return term1 - term2
        elif option_type.lower() in ['put','p']:
            term2 = self.r * self.K * math.exp(-self.r * self.T) * norm.cdf(-self.d2())
            return term1 + term2
        else:
            raise ValueError("Invalid option type. Use 'call' or 'put'")

    def vega(self, calc_type='default') -> float:
        """
        Calculate the vega of the option

        Returns:
            Vega of the option (float)
        """
        return self.S * norm.pdf(self.d1()) * math.sqrt(self.T) * math.exp(-self.r*self.T)

    def rho(self, option_type:str='call', calc_type='default') -> float:
        """
        Calculate the rho of a call or put option

        Parameters:
            option_type (str): Type of the option ('call' or 'put')
        
        Returns:
            Rho of the option (float)
        """
        if option_type.lower() in ['call','c']:
            return self.K * self.T * math.exp(-self.r * self.T) * norm.cdf(self.d2())
        elif option_type.lower() in ['put','p']:
            
            return -self.K * self.T * math.exp(-self.r * self.T) * norm.cdf(-self.d2())
        else:
            raise ValueError("Invalid option type. Use 'call' or 'put'")
                     
    # def implied_volatility(self, market_price:float, option_type:str='call', tol:float=1e-6, max_iterations:int=100) -> float:
    #     """
    #     Estimate the implied volatility using Brent's method.

    #     Parameters:
    #         market_price (float): Observed market price of the option
    #         option_type (str): 'call' or 'put'
    #         tol (float): Tolerance level for convergence
    #         max_iterations (int): Maximum number of iterations

    #     Returns:
    #         Implied volatility (float)
    #     """
    #     def objective_function(vol):
    #         self.sigma = vol
    #         return self.price(option_type=option_type) - market_price

    #     try:
    #         iv = brentq(
    #             objective_function,
    #             a=1e-6,
    #             b=5.0,
    #             xtol=tol,
    #             maxiter=max_iterations
    #         )
    #         return iv
    #     except ValueError:
    #         raise ValueError("Implied volatility could not be determined. Try adjusting bounds or check input values.")
            
    def implied_volatility(self, market_price:float, option_type:str='call') -> float:
        """
        Estimate the implied volatility using Brent's method.

        Parameters:
            market_price (float): Observed market price of the option
            option_type (str): 'call' or 'put'
            tol (float): Tolerance level for convergence
            max_iterations (int): Maximum number of iterations

        Returns:
            Implied volatility (float)
        """
        
        def objective_function(vol):
            self.sigma = vol
            return self.price(option_type=option_type) - market_price

        try:
            iv = brentq(
                objective_function,
                a=-10.0,
                b=10.0
            )
            return iv
        except:
            return np.nan
            # raise ValueError("Implied volatility could not be determined. Try adjusting bounds or check input values.")
            
    def intrinsic_value(self, option_type:str='call') -> float:
        """
        Calculate the intrinsic value of a call or put option.
    
        Parameters:
            option_type (str): Type of the option ('call' or 'put')
    
        Returns:
            Intrinsic value of the option (float)
        """
        if option_type.lower() in ['call', 'c']:
            return max(self.S - self.K, 0)
        elif option_type.lower() in ['put', 'p']:
            return max(self.K - self.S, 0)
        else:
            raise ValueError("Invalid option type. Use 'call' or 'put'")


if __name__ == '__main__':
    bs = BlackScholes(S=100, K=110, T=1, r=0.05, sigma=0.2)
    print("Call Price:", bs.price('call'))
    print("Put Price:", bs.price('put'))
    print("Delta (Call):", bs.delta('call'))
    print("Delta (Put):", bs.delta('put'))
    print("Gamma:", bs.gamma())
    print("Theta (Call):", bs.theta('call'))
    print("Theta (Put):", bs.theta('put'))
    print("Vega:", bs.vega())
    print("Rho (Call):", bs.rho('call'))
    print("Rho (Put):", bs.rho('put'))
    print("Implied Volatility:", bs.implied_volatility(market_price=10, option_type='call'))
        





        