# -*- coding: utf-8 -*-
"""
Created on Thu Feb 26 14:49:33 2026

@author: Manisha.Khandelwal
"""



import pandas as pd
import json
import warnings
warnings.filterwarnings('ignore')
from pathlib import Path
from .Framework import EvsIndexFramework
BASE_DIR = Path(__file__).resolve().parent / "Derivative"


        

def daily_index_job(ticker,run_dt,config_data,
                            Option_price_data,int_rate_data,Ref_und_price_data,Settle_Und_price_data,Futures_expiry_data,Twap_data,Futures_settle_data,upload_db=True):
    holidays = pd.read_excel(BASE_DIR / f"{config_data['Holidays']}")
    if run_dt == pd.to_datetime('2025-1-2'):
        base_date_flag = True
    else:
        base_date_flag = False
        
    if run_dt in holidays:
        yield f"{ticker} is on holiday for {run_dt.strftime('%Y-%m-%d')}" 
    else:
        funding_cst = 0
        composite_df = pd.DataFrame()
        composite_combined_df= pd.DataFrame()
        evs_index_engine = EvsIndexFramework(ticker, run_dt, config_data,holidays,Option_price_data,int_rate_data,Ref_und_price_data,Settle_Und_price_data,Futures_expiry_data,Twap_data,Futures_settle_data)
        evs_index_engine.load_data()
        for i in config_data["UndStrategy"]:
            data = evs_index_engine.calc_option_package(i)
            
            combined_option_package_df = evs_index_engine.calc_combined_option_package(i,data)
            if base_date_flag:
                funding_cst = 0
            else:
                combined_op_package_prev = combined_option_package_df
            composite_df = pd.concat([composite_df,data])
            composite_combined_df = pd.concat([composite_combined_df,combined_option_package_df])
# %%
               
        evs_index_engine.master_data['Selected_Strips_Stacked'] = composite_df
        composite_delta_df =pd.DataFrame() 
        composite_wndw_combined_df = pd.DataFrame()
        for i in config_data["UndStrategy"]:      
            
            wndw_combined_df, combined_option_package_delta_hedged_df = evs_index_engine.Delta_Hedging(i,composite_combined_df[composite_combined_df['Strategy_code']==i])            
            composite_delta_df = pd.concat([composite_delta_df,combined_option_package_delta_hedged_df])
            composite_wndw_combined_df = pd.concat([composite_wndw_combined_df, wndw_combined_df])
        evs_index_engine.master_data['Combined_Option_Package'] = composite_wndw_combined_df
        
        evs_index_engine.master_data["Delta_Hedge"] = composite_delta_df
        
        dd = composite_delta_df.groupby(['Strategy_code','Trade_Start_Date'])[['Strategy_code','Total_DeltaPnl']].tail(1).reset_index()
        
        evs_index_engine.master_data["Delta_pnl"] = dd["Total_DeltaPnl"].sum()
        delta_pnl = evs_index_engine.master_data["Delta_pnl"] 
        MTM,vega_pnl = evs_index_engine.Calc_OTC_Price_Adj(composite_wndw_combined_df.reset_index())
        evs_index_engine.master_data["option_pnl"] = MTM
        vega_pnl = vega_pnl*evs_index_engine.cfg['UNDRLYNG_STRAT_OPI']
        evs_index_engine.master_data["vega_pnl"] = vega_pnl
        yield f"Index is calculating for {evs_index_engine.run_dt}"
        if base_date_flag:
            evs_index_engine.master_data["idx_level"] = 100
        else:
            evs_index_engine.master_data["idx_level"] = evs_index_engine.ds_prev["idx_level"] + (evs_index_engine.master_data['Selected_Strips_Stacked']['qty_mult'].iloc[0])* (MTM - vega_pnl + delta_pnl)
        evs_index_engine.serialize_daily_state()
        evs_index_engine.serialize_recon_data()
        
    
def run_index_generator():
    tickers = ['BAEIVOLE']
    for ticker in tickers:
        config_file_path = BASE_DIR / f"config_{ticker}.json"
        # loading config data
        with open(config_file_path, "rb") as config_file:
            config_data = json.load(config_file)
            config_data = config_data[ticker]
        
        upload_db = False
        
        start_dt = pd.to_datetime('2025-1-2')
        end_dt = pd.to_datetime('2025-1-10')
        # start_dt = pd.to_datetime('today').date() - BDay(1)
        # end_dt = pd.to_datetime('today').date() - BDay(1)
        _date_range = pd.bdate_range(start=start_dt, end=end_dt)
        
        
        Option_price_data = pd.read_excel(BASE_DIR / f"{config_data['Data']}",sheet_name = f"{config_data['OptionDataDbMapping']['evs_ident']}")
        int_rate_data = pd.read_excel(BASE_DIR / f"{config_data['Data']}",sheet_name = f"{config_data['IntRateTickers']}")
        Ref_und_price_data = pd.read_excel(BASE_DIR / f"{config_data['Data']}",sheet_name = f"{config_data['RefUndDataDbMapping']['ticker']}")
        Settle_Und_price_data = pd.read_excel(BASE_DIR / f"{config_data['Data']}",sheet_name = f"{config_data['SettleUndDataDbMapping']['ticker']}")
        Futures_expiry_data = pd.read_excel(BASE_DIR / f"{config_data['Data']}",sheet_name = f"{config_data['FutExDataDbMapping']['ticker']}")
        Twap_data = pd.read_excel(BASE_DIR / f"{config_data['Data']}",sheet_name = "Twap")
        Futures_settle_data = pd.read_excel(BASE_DIR / f"{config_data['Data']}",sheet_name = "Future_Price")

        for run_dt in (_date_range):
            yield from daily_index_job(ticker,run_dt,config_data, 
                            Option_price_data,int_rate_data,Ref_und_price_data,Settle_Und_price_data,Futures_expiry_data,Twap_data,Futures_settle_data,upload_db )
        
        yield f"DONE"
