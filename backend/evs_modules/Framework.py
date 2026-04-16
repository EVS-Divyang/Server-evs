import numpy as np
import json
import os
import pandas as pd
import sys
from evs_modules.evs_index_utils import df_to_dict,dict_to_df,calc_alpha
from evs_modules.evs_options_lab_v3 import BlackScholes
from numpy.typing import ArrayLike
from pandas.tseries.offsets import BDay,CustomBusinessDay
from pathlib import Path
from datetime import timedelta, datetime
BASE_DIR = Path(__file__).resolve().parent / "Derivative"


class EvsIndexFramework:
    def __init__(self, ticker, run_dt, cfg,holidays,Option_price_data,int_rate_data,Ref_und_price_data,Settle_Und_price_data,Futures_expiry_data,Twap_data,Futures_settle_data):
        self.ticker = ticker
        self.run_dt = run_dt
        self.cfg = cfg   # config data
        self.holidays = pd.to_datetime(holidays['holidays'])
        self.Option_price_data = Option_price_data
        self.int_rate_data = int_rate_data
        self.Ref_und_price_data = Ref_und_price_data
        self.Settle_Und_price_data = Settle_Und_price_data
        self.Futures_expiry_data = Futures_expiry_data
        self.Futures_settle_data = Futures_settle_data
        self.Twap_data = Twap_data
        self.run_dt_prev = run_dt - CustomBusinessDay(1,holidays=self.holidays)
        self.ACT = (self.run_dt - self.run_dt_prev).days/360
        if self.run_dt == pd.to_datetime('2025-1-2'):
            self.base_date_flag = True
        else:
            self.base_date_flag = False
            self.ds_prev = self._deserialize_daily_state()# previous day daily state
        self.master_data = {}
        
        # Making ident for twap windows
        twap_windows= pd.json_normalize(cfg['TwapWindows'],sep="_")
        twap_windows = twap_windows.melt(var_name="path",value_name = "ident")
        twap_ident = twap_windows[twap_windows["path"].str.contains("IDENT")].copy()
        twap_ident[["strat", "wndw","type","field"]] = twap_ident["path"].str.split("_",expand = True)
        twap_ident["wndw"] = twap_ident["wndw"].str.extract(r"(\d+)")
        self.twap_ident = twap_ident[["strat","wndw" , "type","ident"]]
        twap_int = twap_windows[~twap_windows["path"].str.contains("IDENT")].copy()
        twap_int[["strat", "wndw","type"]] = twap_int["path"].str.split("_",expand = True)
        twap_int["wndw"] = twap_int["wndw"].str.extract(r"(\d+)")
        self.twap_int = twap_int[["strat", "wndw", "type","ident"]]
        self.twap_int = self.twap_int.pivot(index=["strat", "wndw"],columns= "type", values = "ident").reset_index()
        
        twap_windows_exp= pd.json_normalize(cfg['TwapWindowsExp'],sep="_")
        twap_windows_exp = twap_windows_exp.melt(var_name="path",value_name = "ident")
        twap_ident_exp = twap_windows_exp[twap_windows_exp["path"].str.contains("IDENT")].copy()
        twap_ident_exp[["strat", "wndw","type","field"]] = twap_ident_exp["path"].str.split("_",expand = True)
        twap_ident_exp["wndw"] = twap_ident_exp["wndw"].str.extract(r"(\d+)")
        self.twap_ident_exp = twap_ident_exp[["strat","wndw","type","ident"]]
        twap_int_exp = twap_windows_exp[~twap_windows_exp["path"].str.contains("IDENT")].copy()
        twap_int_exp[["strat", "wndw","type"]] = twap_int_exp["path"].str.split("_",expand = True)
        twap_int_exp["wndw"] = twap_int_exp["wndw"].str.extract(r"(\d+)")
        self.twap_int_exp = twap_int_exp[["strat","wndw","type","ident"]]
        self.twap_int_exp = self.twap_int_exp.pivot(index=["strat", "wndw"],columns= "type", values = "ident").reset_index()
        
        
    def get_price(self, dt, ident):
        Futures_settle_data = self.Futures_settle_data.loc[self.Futures_settle_data['date']==dt]
        Futures_settle_data = Futures_settle_data.loc[Futures_settle_data['ident']==ident]
        
        self.fut_price = Futures_settle_data['px'].iloc[0]
        return self.fut_price
    
    def array_extrapolation(self,cost_charges_arr: ArrayLike, cost_ref_arr: ArrayLike, spot: float)->float:
        mask = cost_ref_arr<=spot
        if not np.any(mask):
            return np.nan
        else:
            return float(cost_charges_arr[np.argmax(cost_ref_arr * mask)])
    
    def load_data(self):

        self.master_data['Index_Holidays'] = self.holidays
        Option_price_data = self.Option_price_data.loc[self.Option_price_data['trade_date']==self.run_dt]  
        
        Option_price_data.columns = ['evs_ident', 'trd_dt', 'bid', 'ask', 'settle']
        new_cols = ['ident', 'undrlyng_ident', 'expry_type', 'Expiry', 'Strike', 'Option_Type']
        Option_price_data.loc[:, new_cols] = Option_price_data['evs_ident'].str.split('_', expand=True).values
        Option_price_data = Option_price_data.drop(['ident'], axis=1)
        Option_price_data['trd_dt'] = pd.to_datetime(Option_price_data['trd_dt'], format='%Y-%m-%d')
        Option_price_data['Expiry'] = pd.to_datetime(Option_price_data['Expiry'], format='%Y-%m-%d')
        Option_price_data['Strike'] = Option_price_data['Strike'].astype(float)
        Option_price_data.rename(columns={'trd_dt' :'Trade_Date'}, inplace = 'True')
       
        self.master_data['Options_Data'] = Option_price_data
        
        _start_day = self.run_dt - CustomBusinessDay(abs(self.cfg['IntRateDataDbMapping']['range']['start']),holidays=self.holidays)
        _end_day = self.run_dt - CustomBusinessDay(abs(self.cfg['IntRateDataDbMapping']['range']['end']),holidays=self.holidays)
        int_rate_data = self.int_rate_data.query("date >= @_start_day and date <= @_end_day")        
        int_rate_data.drop(columns=['id_px','id_source','date_created'], inplace=True)
        self.master_data['Int_Rate_Data'] = int_rate_data
        
        _start_day = self.run_dt - CustomBusinessDay(abs(self.cfg['TwapDataDbMapping']['range']['start']),holidays=self.holidays)
        _end_day = self.run_dt - CustomBusinessDay(abs(self.cfg['TwapDataDbMapping']['range']['end']),holidays=self.holidays)
        
        Ref_und_price_data = self.Ref_und_price_data.query("date >= @_start_day and date <= @_end_day")        
        Ref_und_price_data = Ref_und_price_data[self.cfg['RefUndDataDbMapping']['columns']]
        Ref_und_price_data.rename(columns={'date':'Date','px':self.cfg['RefUndDataDbMapping']['ticker']}, inplace=True)
        self.master_data['Ref_Und_Price_Data'] = Ref_und_price_data
       
        Settle_Und_price_data = self.Settle_Und_price_data.loc[self.Settle_Und_price_data['date']==_end_day]       
        Settle_Und_price_data.rename(columns={'date':'Date','px':self.cfg['SettleUndDataDbMapping']['ticker']}, inplace=True)
        self.master_data['Settle_Und_price_data'] = Settle_Und_price_data
        if self.master_data['Settle_Und_price_data'].empty:
            self.master_data['Settle_Und_price_data'] = np.nan
        
          
        twap_wndw = self.twap_ident.loc[self.twap_ident["ident"]!="N/A","ident"].values.tolist()
        # twap_wndw.extend(self.twap_ident_exp.loc[self.twap_ident_exp["ident"]!="N/A","ident"].values.tolist())
        twap_wndw = list(set(twap_wndw))
        twap_wndw_str = ",".join([f"'{x}'" if isinstance(x, str) else str(x) for x in twap_wndw])
        Twap_data = self.Twap_data.query("date >= @_start_day and date <= @_end_day")        
        Twap_data = Twap_data.loc[Twap_data['window'].isin(twap_wndw)]        
        self.master_data['Twap_data'] = Twap_data
        
        
    def _select_option_expiry(self, available_expiries, expiries_to_select):
        '''
        Select expiries based on the inputs from the available expiries in the universe

        '''
        selected_expiries = []
        min_days_to_expiry = expiries_to_select[str(self.strat)]['min_days_to_expiry']
          
        if self.cfg['Ex_type'] == "Abs":
            expiry_list = available_expiries['Expiry'].unique()
            value=pd.to_datetime(expiry_list)
            target_date = self.run_dt + CustomBusinessDay(min_days_to_expiry,holidays=self.holidays)   
            expiry = min(value,key=lambda x:abs((x-target_date).days))
        else:    
            available_expiries['Expiry_Selection_Date_Threshold'] = available_expiries['Expiry'] - CustomBusinessDay(min_days_to_expiry,holidays=self.holidays)
            expiry = available_expiries.query("Expiry_Selection_Date_Threshold > @self.run_dt")['Expiry'].iloc[0]
        
        
        selected_expiries.append(expiry)
            
        return selected_expiries
    
    def fut_expiration_day(self,available_expiries,expiries_to_select):
         min_days_to_expiry = expiries_to_select[str(self.strat)]['min_days_to_expiry']
         available_expiries['Expiry_Selection_Date_Threshold'] = available_expiries['ltd'] - CustomBusinessDay(min_days_to_expiry,holidays=self.holidays)
         expiry = available_expiries.query("Expiry_Selection_Date_Threshold > @self.run_dt")['ltd'].iloc[0]
         return expiry
    
   
    def _calc_AvailableOptions_Fwd_CenterStrike(self, contract=None, twap_contract=None, expiry=None):
        options_df = self.master_data['Options_Data'].query('Trade_Date==@self.run_dt & Expiry==@expiry')
        options_df.insert(3, 'Underlier_Contract', contract)
        options_df.insert(4, 'Underlier_TWAP_Contract', twap_contract)
        options_df.rename(columns = {'evs_ident':'Option_Ticker','settle':'Settle'},inplace = True)        
        daily_available_options_df = options_df[['Option_Ticker','Settle']]
        if (contract is None) and (twap_contract is None): # this will be True if we are fetching option_chain for previous expiries present in combined_option_package
            return daily_available_options_df
        else:
            strikes_with_put_and_call = options_df['Strike'].value_counts()
            strikes_with_put_and_call = sorted(strikes_with_put_and_call[strikes_with_put_and_call==2].index.values)
            options_df = options_df.query('Strike in @strikes_with_put_and_call')           
            put_call_df = pd.DataFrame(columns=['Strike'], data=strikes_with_put_and_call)
            put_call_df = pd.merge(put_call_df, options_df.query("Option_Type=='C'")[['Option_Ticker','Strike','Settle','Option_Type']], on='Strike', how='left')
            put_call_df = pd.merge(put_call_df, options_df.query("Option_Type=='P'")[['Option_Ticker','Trade_Date','Underlier_Contract','Underlier_TWAP_Contract','Strike','Expiry','Settle','Option_Type']], on='Strike', how='left', suffixes=('_Call','_Put'))
            put_call_df.rename(columns={'Trade_Date':'Trade_Start_Date'}, inplace=True)
            put_call_df['Trade_End_Date'] = put_call_df['Expiry']
            put_call_df = put_call_df[['Trade_Start_Date','Trade_End_Date','Option_Ticker_Call','Option_Ticker_Put','Strike','Underlier_Contract','Underlier_TWAP_Contract','Expiry','Settle_Call','Settle_Put','Option_Type_Call','Option_Type_Put']]
            put_call_df['Settle_Diff'] = put_call_df['Settle_Call'] - put_call_df['Settle_Put']
            put_call_df['Settle_Diff_Abs'] = abs(put_call_df['Settle_Diff'])
            put_call_df['Underlier_Settle'] = self.get_price(self.run_dt, twap_contract)
            put_call_df['bus_yrs_expry'] = np.busday_count(np.datetime64(self.run_dt,'D'), put_call_df["Expiry"].values.astype("datetime64[D]") , holidays=np.array(self.holidays, dtype="datetime64[D]")) / 252
            put_call_df['Term_To_Expiry'] = ((put_call_df['Expiry'] - self.run_dt).dt.days)/self.cfg['DaysInYear']
            int_rate_ticker = self.cfg['IntRateTickers']
            put_call_df['Int_Rate'] = self.master_data['Int_Rate_Data'].query('date==@self.run_dt & ident==@int_rate_ticker')['px'].iloc[0]
            put_call_df['Compound_Factor'] =  np.exp((put_call_df['Int_Rate']/100)*put_call_df['Term_To_Expiry'])
            if self.cfg['ForwardType'] == "Forward":
                put_call_df['Center_Strike'] = put_call_df.sort_values(by=['Settle_Diff_Abs','Strike'])['Strike'].iloc[0]
                put_call_df['Fwd_Level'] = np.where(put_call_df['Strike']==put_call_df['Center_Strike'],
                                                    put_call_df['Center_Strike'] + put_call_df['Compound_Factor']*(put_call_df['Settle_Call']-put_call_df['Settle_Put']),
                                                    np.nan)
                put_call_df['Fwd_Level'].fillna(method='ffill', inplace=True)
                put_call_df['Fwd_Level'].fillna(method='bfill', inplace=True)
                        
                # determination of selected center strike
                put_call_df['Strike_Dist_From_Fwd'] = abs(put_call_df['Strike'] - put_call_df['Fwd_Level'])
                put_call_df['Selected_Center_Strike'] = put_call_df.sort_values(by=['Strike_Dist_From_Fwd','Strike'])['Strike'].iloc[0]
            else:
                
                op_type = self.cfg["UndStrategyInfo"][str(self.strat)]["UNDRLYNG_STRAT_OPT_TYPE"]
                if op_type =='C':
                    put_call_df.rename(columns={'Trade_Date':'Trade_Start_Date','Option_Ticker_Call': 'Option_Ticker','Option_Type_Call':'Selected_Option_Type','Settle_Call':'Option_Settle'},inplace=True)
                    put_call_df.drop(columns=['Option_Ticker_Put','Option_Type_Put','Settle_Diff','Settle_Diff_Abs'],inplace=True)
                else:
                    put_call_df.rename(columns={'Trade_Date':'Trade_Start_Date','Option_Ticker_Put': 'Option_Ticker','Option_Type_Put':'Selected_Option_Type','Settle_Put':'Option_Settle' },inplace=True)
                    put_call_df.drop(columns=['Option_Ticker_Call','Option_Type_Call','Settle_Diff','Settle_Diff_Abs'],inplace=True)
                put_call_df['Fwd_Level'] = put_call_df['Underlier_Settle']
                     
            return daily_available_options_df, put_call_df
        
    
    def _calc_strip_delta(self, options_df):
        after_roll_flag = self.run_dt > options_df['Trade_Start_Date']
        roll_flag = self.run_dt == options_df['Trade_Start_Date']
        expiry_flag = self.run_dt == options_df['Expiry']
        # determination of delta for new_strip_df:
        if roll_flag.sum() == len(roll_flag):
            # this condition will be True only if options_df == new_strip_df
            options_df['Option_Delta'] = options_df.apply(
                lambda row: BlackScholes(
                S=row['Underlier_Settle'],
                K=row['Strike'],
                T=row['bus_yrs_expry'],
                sigma=row['Strip_Vol']
                ).delta(option_type=row['Selected_Option_Type']), axis=1
            )
        
        return options_df
    
    def _calc_target_options(self,options_df,TARGET_SELECTION,SELECTION_TYPE,N_OPTIONS):
        if SELECTION_TYPE=="Moneyness":
            options_df['Option_Moneyness'] = (options_df['Option_Moneyness'].apply(lambda x: abs(x - TARGET_SELECTION)))
            selected_strip_df=options_df.sort_values(by='Option_Moneyness').head(N_OPTIONS)
        else:
            options_df['target_Delta'] = (options_df['Option_Delta'].apply(lambda x: abs(x - TARGET_SELECTION)))
            selected_option_df=options_df.sort_values(['target_Delta','Strike'], ascending=[True,True])           
            if self.cfg['UNDRLYNG_STRAT_STK_VOL_PNTS'][self.strat-1] != 'N/A':
                hos = selected_option_df.loc[:, 'Strike'].max()
                selected_option_df = selected_option_df.loc[(selected_option_df.loc[:, 'Option_Settle'] >= self.cfg['UNDRLYNG_STRAT_SETTLE_FLTRNG'][self.strat-1])
                    & (selected_option_df.loc[:, 'Strike'] <= (self.cfg['UNDRLYNG_STRAT_STK_VOL_PNTS'][self.strat-1]+hos))]
                selected_option_df = selected_option_df.sort_values(by=['Option_Settle', 'Strike'], ascending=[True, True])
            selected_strip_df = selected_option_df.head(N_OPTIONS) 
       
        return selected_strip_df
        
    
    def _calc_strip_imp_vol(self, options_df):
        options_df['Strip_Vol'] = options_df.apply(
            lambda row: BlackScholes(
            S=row['Underlier_Settle'],
            K=row['Strike'],
            T=row['bus_yrs_expry'],
            CF = row['Compound_Factor'],
            ).implied_volatility(market_price=row['Option_Settle'],option_type=row['Selected_Option_Type']), axis=1
        )
        
        return options_df
    
    def _num_option_units(self,options_df):
        spot = self.cfg['RefUndDataDbMapping']['ticker']
        spot_px = self.master_data['Ref_Und_Price_Data'].loc[self.master_data['Ref_Und_Price_Data']["Date"] ==self.run_dt,spot].iloc[0]
        if self.cfg["UNDRLYNG_STRAT_FXD_SZNG"][self.strat-1]== 'N/A':
            options_df['Units'] = self.cfg["UNDRLYNG_STRAT_PSTN"][self.strat-1] / (spot_px*self.cfg["UNDRLYNG_STRAT_NUM_STK"][self.strat-1])
        else:
            options_df['Units'] = self.cfg["UNDRLYNG_STRAT_PSTN"][self.strat-1] / (self.cfg["UNDRLYNG_STRAT_FXD_SZNG"][self.strat-1]*self.cfg["UNDRLYNG_STRAT_NUM_STK"][self.strat-1])
        return options_df
    
    def calc_option_package(self, strat):
        self.strat = strat
        # determination of applicable option_expiries
        ex_df = self.master_data['Options_Data'][['Expiry','expry_type']]
        ex_df = ex_df[ex_df['expry_type']==self.cfg['EX'][self.strat-1]]
        monthly_available_expiries =pd.to_datetime(ex_df['Expiry']).drop_duplicates().to_frame().sort_values(by=['Expiry'])
        monthly_available_expiries = monthly_available_expiries[~monthly_available_expiries["Expiry"].isin(self.holidays)]
        monthly_expiries_to_select = self.cfg['OptionExpiriesToSelect'][self.cfg['EX'][self.strat-1]]
        expiry = self._select_option_expiry(monthly_available_expiries, monthly_expiries_to_select)
        Futures_expiry_data = self.Futures_expiry_data
        available_fut_expiry = pd.to_datetime(Futures_expiry_data['ltd']).drop_duplicates().to_frame().sort_values(by=['ltd'])
        fut_expiry = self.fut_expiration_day(available_fut_expiry,monthly_expiries_to_select)
        
        self.master_data['Futures_Data'] = Futures_expiry_data[Futures_expiry_data["ltd"]==fut_expiry]['ident'].iloc[0]
        self.master_data['Futures_Data_Cur'] = Futures_expiry_data[Futures_expiry_data["ltd"]==fut_expiry]
        
        
        self.master_data['Available_Options'] = {}
        self.master_data['Main_Calc_Options'] = {}
        self.master_data['Full_Strip_Vol_Params']= {}
        self.master_data['Full_Strip'] = {}
        self.master_data['Selected_Strip'] = {}
        # determination of applicable underlier contract
        underlier_contract_year = self.run_dt.year+1 if self.run_dt.month==12 else self.run_dt.year
        underlier_contract = self.master_data['Futures_Data'].split()[0]
        
        underlier_twap_contract = self.master_data['Futures_Data']
        
        # determination of available_options, forward_level and center_strike
        daily_available_options_df, put_call_df = self._calc_AvailableOptions_Fwd_CenterStrike(underlier_contract,underlier_twap_contract,expiry)
        self.master_data['Available_Options'].setdefault(self.strat, {})[expiry[0].strftime('%Y-%m-%d')] = daily_available_options_df
        
        # determination of strip full_volatility
        full_strip_df = self._calc_strip_imp_vol(put_call_df) 

        # determination of option_delta
        full_strip_df = self._calc_strip_delta(full_strip_df)
        self.master_data['Full_Strip'].setdefault(self.strat, {})[expiry[0].strftime('%Y-%m-%d')] = full_strip_df
        
        # determination of selected_strip

        selected_strip_df = self._calc_target_options(full_strip_df,self.cfg['TARGET_SELECTION'][int(self.strat)-1],self.cfg['SelectionType'],self.cfg['NOption'])
         
        selected_strip_df = self._num_option_units(selected_strip_df)

        if (self.cfg["UNDRLYNG_STRAT_DPNDNT"][self.strat-1])==0:
            if self.base_date_flag:
                selected_strip_df['qty_mult'] = 100*self.cfg["UNDRLYNG_STRAT_NTNL_MULT"][self.strat-1]
            else:
                selected_strip_df['qty_mult'] = self.ds_prev["idx_level"]*self.cfg["UNDRLYNG_STRAT_NTNL_MULT"][self.strat-1]
        
       
        self.master_data['Selected_Strip'].setdefault(self.strat, {})[expiry[0].strftime('%Y-%m-%d')] = selected_strip_df
        selected_strips_df_stacked = pd.concat([strip_df for strip_df in self.master_data['Selected_Strip'][self.strat].values()], ignore_index=True, axis=0)
        
        return selected_strips_df_stacked
    
    def calc_combined_option_package(self,strat,data):
        # combined option_package = [previous option_package + new option_package]
        if self.base_date_flag:
            combined_option_package_prev_df=pd.DataFrame()
        else:
            combined_option_package_prev_df = self.ds_prev['Combined_Option_Package'].query("Trade_End_Date>=@self.run_dt & Strategy_code==@strat")
        combined_option_package_df = pd.concat([combined_option_package_prev_df,data])
        combined_option_package_df['Date'] = self.run_dt
        combined_option_package_df.reset_index(drop=True, inplace=True)
        # adding available_options of expiries already present in previous_option_package
        _expiry_list = combined_option_package_df['Expiry'].drop_duplicates().dt.date.tolist()
        for _expiry in _expiry_list:
            if _expiry.strftime('%Y-%m-%d') not in self.master_data['Available_Options'][strat]:
                self.master_data['Available_Options'].setdefault(self.strat, {})[_expiry.strftime('%Y-%m-%d')] =  self._calc_AvailableOptions_Fwd_CenterStrike(expiry=pd.to_datetime(_expiry))
                
        combined_option_package_df = self._calc_combined_package_option_prices(combined_option_package_df)
        
        combined_option_package_df = self._calc_combined_package_option_delta(combined_option_package_df)
        combined_option_package_df['Strategy_code'] = self.strat
        if self.base_date_flag:
            return combined_option_package_df
       
        if self.run_dt == pd.to_datetime("2025-01-03"):
            new_and_old_cols = {
                    'Underlier_Settle_t-1':'Underlier_Settle_t',
                    'Fwd_Level_t-1':'Fwd_Level_t', 
                    'Option_Settle_t-1':'Option_Settle_t',
                    'Option_IV_t-1' : 'Option_IV',
                    'strp_used_delta_t-1' : 'strp_used_delta_lastwnd',
                    'Exec_delta_t-1' : 'Exec_delta_lastwnd',
                    'Used_Dh_Exec_t-1' : 'Used_Dh_Exec_lastwnd'
                    }
        else:      
            new_and_old_cols = {
                    'Underlier_Settle_t-1':'Underlier_Settle_t',
                    'Fwd_Level_t-1':'Fwd_Level_t', 
                    'Option_Settle_t-1':'Option_Settle_t',
                    'Option_IV_t-1' : 'Option_IV',
                    'strp_used_delta_t-1' : 'strp_used_delta_lastwnd',
                    'Exec_delta_t-1' : 'Exec_delta_lastwnd',
                    'Used_Dh_Exec_t-1' : 'Used_Dh_Exec_lastwnd'
                    ,'Underlier_Settle_t-2':'Underlier_Settle_t-1',
                    'Fwd_Level_t-2':'Fwd_Level_t-1', 
                    'Option_Settle_t-2':'Option_Settle_t-1',
                    'Option_IV_t-2' : 'Option_IV_t-1',
                    'strp_used_delta_t-2' : 'strp_used_delta_t-1',
                    'Exec_delta_t-2' : 'Exec_delta_t-1',
                    'Used_Dh_Exec_t-2' : 'Used_Dh_Exec_t-1'
                }
        for new_col,old_col in new_and_old_cols.items():
            combined_option_package_df[new_col] = pd.Series(combined_option_package_prev_df[old_col].tolist() + [np.nan]*(len(combined_option_package_df)-len(combined_option_package_prev_df)))

        combined_option_package_df.drop(columns=['strp_used_delta_lastwnd','Exec_delta_lastwnd','Used_Dh_Exec_lastwnd'],inplace=True)
        return combined_option_package_df
        
    
    def _calc_combined_package_option_prices(self, options_df):
        
        options_df['Intrinsic_Value_t'] = options_df.apply(
            lambda row: BlackScholes(
            row['Underlier_Settle'],
            row['Strike']
            ).intrinsic_value(row['Selected_Option_Type']), axis=1
        )
        available_options_df = pd.concat([i for _df in self.master_data['Available_Options'].values()
                                          for i in _df.values()], ignore_index=True, axis=0)
        available_options_df = available_options_df.drop_duplicates(subset=['Option_Ticker'])
        
        options_df['Option_Settle_Available'] = options_df['Option_Ticker'].isin(available_options_df['Option_Ticker'])
                
        options_df['Option_Settle_t'] = pd.merge(options_df, available_options_df, on='Option_Ticker', how='left')['Settle']
        
        options_df['Option_Settle_t'] = np.where((options_df['Date'] < options_df['Expiry']) & options_df['Option_Settle_Available'],
                                                                   options_df['Option_Settle_t'], np.nan)
        options_df['Option_Settle_t'] = np.where((options_df['Date'] < options_df['Expiry']) & ~options_df['Option_Settle_Available'],
                                                                   options_df['Intrinsic_Value_t'], options_df['Option_Settle_t'])
        options_df['Option_Settle_t'] = np.where(options_df['Date'] == options_df['Expiry'],
                                                                   options_df['Intrinsic_Value_t'], options_df['Option_Settle_t'])
        options_df['Fwd_Level_t'] = options_df.query('Trade_Start_Date==@self.run_dt')['Fwd_Level'].iloc[0]
        
        options_df['Underlier_Settle_t'] = options_df['Fwd_Level_t']
        return options_df
    
    def _calc_combined_package_option_delta(self, options_df):
        options_df['Term_To_Expiry_t'] = ((options_df['Expiry'] - self.run_dt).dt.days)/self.cfg['DaysInYear']
        options_df['bus_yrs_expry_t'] = np.busday_count(np.datetime64(self.run_dt,'D'), options_df["Expiry"].values.astype("datetime64[D]") , holidays=np.array(self.holidays, dtype="datetime64[D]")) / 252
            
        options_df['Int_Rate_tm1'] = self.master_data['Int_Rate_Data'].query('date==@self.run_dt_prev')['px'].iloc[0]
        options_df['Int_Rate_t'] = options_df.query('Trade_Start_Date==@self.run_dt')['Int_Rate'].iloc[0]
        options_df['Compound_Factor_t'] =  np.exp((options_df['Int_Rate_t']/100)*options_df['Term_To_Expiry_t'])
            
        options_df['Option_IV'] = options_df.apply(
                                                lambda row: BlackScholes(S=row['Fwd_Level_t'],K=row['Strike'], T=row['bus_yrs_expry_t'],CF = row['Compound_Factor_t']
                                             ).implied_volatility(market_price=row['Option_Settle_t'],option_type=row['Selected_Option_Type']), axis=1
                                                )
        return options_df
    
    
    def Calc_OTC_Price_Adj(self, options_df):
        condition1 = options_df['Trade_Start_Date'] == self.run_dt
        if not (self.base_date_flag):
            options_df.loc[~condition1,"OTC_spread1"] = (options_df.loc[~condition1,"Option_Settle_t"]-options_df.loc[~condition1,"Option_Settle_t-1"] ) * options_df.loc[~condition1,'Units'] * self.cfg['UNDRLYNG_STRAT_OPI']
            MTM_PnL=options_df.loc[~condition1, "OTC_spread1"].sum()
        else:
            MTM_PnL =0
        ticker = self.cfg['RefUndDataDbMapping']['ticker']
        VG = self.array_extrapolation(self.cfg['VegaCostCharges'],self.cfg['VegaCostRef'],self.master_data['Ref_Und_Price_Data'].loc[self.master_data['Ref_Und_Price_Data']["Date"] ==self.run_dt_prev,ticker].iloc[0])
        vega_cost_con = options_df['Trade_Start_Date'] == self.run_dt_prev
        options_df.loc[vega_cost_con,"Vega_Cst"] = abs(options_df.loc[vega_cost_con,'Units']*VG) 
        options_df["Vega_Cst"] = np.where(options_df["Vega_Cst"].isna(), 0,options_df["Vega_Cst"] )
        vega_pnl = options_df["Vega_Cst"].sum()
        
        return MTM_PnL, vega_pnl
    
    def Delta_Hedging(self,strat,data): 
        ITB = self.twap_ident[self.twap_ident["type"]=="EXEC"]
        ITB.loc[ITB["ident"]!="N/A","Exec_time"] = ITB["ident"].str.split("_").str[-1]
        ITB.loc[ITB["ident"]!="N/A","Exec_time"] = (pd.to_datetime(self.cfg["CLOSE_TIME"],format="%H:%M") - pd.to_datetime(ITB.loc[ITB["ident"]!="N/A","Exec_time"], format="%H%M")).dt.total_seconds()/(60*60*24*252)
        ITB.loc[ITB["ident"]=="N/A","Exec_time"] = 0
        
        ITB = ITB[["strat","wndw","Exec_time"]]
        
        ITB_exp = self.twap_ident_exp[self.twap_ident_exp["type"]=="EXEC"]
        ITB_exp.loc[ITB_exp["ident"]!="N/A","Exec_time"] = ITB_exp["ident"].str.split("_").str[-1]
        ITB_exp.loc[ITB_exp["ident"]!="N/A","Exec_time"] = (pd.to_datetime(self.cfg["CLOSE_TIME"],format="%H:%M") - pd.to_datetime(ITB_exp.loc[ITB_exp["ident"]!="N/A","Exec_time"], format="%H%M")).dt.total_seconds()/(60*60*24*252)
        ITB_exp.loc[ITB_exp["ident"]=="N/A","Exec_time"] = 0
        ITB_exp = ITB_exp[["strat","wndw","Exec_time"]]
        
         
        wndw = self.twap_int[self.twap_int["strat"]==str(strat)]
        wndw = wndw.merge(ITB, on=["strat","wndw"],how='left')
        wndw_ident = self.twap_ident.pivot(index=["strat", "wndw"],columns= "type", values = "ident").reset_index()
        wndw_ident.rename(columns={"EXEC":"wndw_exec", "OBS" :"wndw_obs"},inplace = 'True')
        wndw = wndw.merge(wndw_ident, on=["strat","wndw"],how='left')
        wndw_exp = self.twap_int_exp[self.twap_int_exp["strat"]==str(strat)]
        wndw_exp = wndw_exp.merge(ITB_exp, on=["strat","wndw"])
        wndw_ident_exp = self.twap_ident_exp.pivot(index=["strat", "wndw"],columns= "type", values = "ident").reset_index()
        wndw_ident_exp.rename(columns={"EXEC":"wndw_exec", "OBS" :"wndw_obs"},inplace = 'True')
        wndw_exp = wndw_exp.merge(wndw_ident_exp, on=["strat","wndw"],how='left')
        data["key"] = wndw["key"] = "normal"
        data.loc[data["Date"] == data["Expiry"], "key"] = wndw_exp["key"] = "expiry"
        final_wndw = pd.concat([wndw,wndw_exp])
        # final_wndw.rename(columns = {"ident":"twap_wndw"}, inplace = 'True')
        delta_hedge = data.merge(final_wndw,on="key",how='left').drop("key", axis =1)
        twaps = self.master_data["Twap_data"]
        delta_hedge['Curr_Delta_Fut'] = self.master_data['Futures_Data']
        delta_hedge = delta_hedge.merge(twaps, left_on =['Date','Underlier_TWAP_Contract','wndw_obs'],right_on=['date','ident','window'],how='left')
        delta_hedge.rename(columns={"px":"twap_obs"},inplace='True')
        delta_hedge.drop(['date','window','ticks_fraction'],axis=1,inplace=True)
        delta_hedge = delta_hedge.merge(twaps, left_on =['Date','ident','wndw_exec'],right_on=['date','ident','window'],how='left')
        delta_hedge.rename(columns={"px":"twap_exec", "ticks_fraction" : "exec_frac"},inplace='True')
        delta_hedge.drop(['date','window','ident'],axis=1,inplace=True)
        
        delta_hedge.loc[delta_hedge["Trade_Start_Date"] == self.run_dt,"Dh_Obs"] = delta_hedge["Fwd_Level"] 
        if not (self.base_date_flag):
            delta_hedge.loc[((delta_hedge["Trade_Start_Date"] != self.run_dt) & (delta_hedge["DOWIT"].isin(["MtM","N/A"]))),"Dh_Obs"] = np.nan
            delta_hedge.loc[(delta_hedge["Trade_Start_Date"] != self.run_dt) & ~(delta_hedge["DOWIT"].isin(["MtM","N/A"])),"Dh_Obs"] = ( delta_hedge['Fwd_Level_t-1'] / delta_hedge['Underlier_Settle_t-1']) * delta_hedge["twap_obs"]
        
        delta_hedge = delta_hedge.merge( self.master_data['Futures_Data_Cur'][["ident","ltd"]], left_on="Curr_Delta_Fut",right_on="ident",how="left")
        delta_hedge.rename(columns={"ltd":"FutExpiry"},inplace='True')
        Dh_exec_con1 = (delta_hedge["Trade_Start_Date"] == self.run_dt) | (delta_hedge["DEWIT"]=="Settle")
        Dh_exec_con2 = ((delta_hedge["DEWIT"]=="EDSP") | (delta_hedge["wndw"]==wndw["wndw"].iloc[-1])) & (self.run_dt == delta_hedge["Expiry"]) & (self.run_dt == delta_hedge["FutExpiry"])
        Dh_exec_con3 = (delta_hedge["DEWIT"]=="EDSP") & (self.run_dt == delta_hedge["Expiry"]) & (self.run_dt != delta_hedge['FutExpiry'])
        delta_hedge.loc[Dh_exec_con1,"Dh_Exec"] =  delta_hedge["Underlier_Settle_t"]
        set_ticker = self.cfg['SettleUndDataDbMapping']['ticker']
        settle_price = self.master_data['Settle_Und_price_data'][set_ticker].iloc[0] if self.master_data['Settle_Und_price_data'] is not np.nan else self.master_data['Settle_Und_price_data']
        delta_hedge.loc[Dh_exec_con2,"Dh_Exec"] =  settle_price
        if not (self.base_date_flag):
            delta_hedge.loc[Dh_exec_con3,"Dh_Exec"] =  (delta_hedge['Underlier_Settle_t-1']/delta_hedge['Fwd_Level_t-1'])* settle_price
        delta_hedge.loc[~(Dh_exec_con1 | Dh_exec_con2 | Dh_exec_con3),"Dh_Exec"] = delta_hedge["twap_exec"]
        
        DEF_con1 = Dh_exec_con1 & ((delta_hedge["DOWIT"]=="MtM") & (delta_hedge["Trade_Start_Date"] != self.run_dt)) 
        DEF_con3 = ~(Dh_exec_con1 | Dh_exec_con2 | Dh_exec_con3 | DEF_con1) & (delta_hedge["wndw"]==wndw["wndw"].iloc[-1]) & (self.run_dt == delta_hedge["Expiry"])
        DEF_con4 = ~(Dh_exec_con1 | Dh_exec_con2 | Dh_exec_con3 | DEF_con1) & (delta_hedge["DOWIT"]=="MtM")
        DEF_con5 = ~(Dh_exec_con1 | Dh_exec_con2 | Dh_exec_con3 | DEF_con1 | DEF_con3 | DEF_con4)
        delta_hedge.loc[Dh_exec_con1 ,"DEF"] = 1
        delta_hedge.loc[DEF_con1 ,"DEF"] = 0
        delta_hedge.loc[Dh_exec_con2,"DEF"] =  1
        delta_hedge.loc[Dh_exec_con3,"DEF"] =  1
        delta_hedge.loc[DEF_con3,"DEF"] =  1
        delta_hedge.loc[DEF_con4,"DEF"] =  0
        delta_hedge.loc[DEF_con5,"DEF"] =delta_hedge["exec_frac"]
        
        new_strip = delta_hedge["Trade_Start_Date"]==self.run_dt
        exit_strip = delta_hedge["Trade_End_Date"]==self.run_dt
        delta_hedge.loc[new_strip,"opt_used_delta"] = delta_hedge.apply(lambda row: BlackScholes(S=float(row["Dh_Obs"] if row["Dh_Obs"] !="N/A" else np.nan),
                                           K = row["Strike"], T = float(row["bus_yrs_expry_t"]), sigma =  self.cfg["UNDRLYNG_STRAT_VAF"][strat-1]*row["Option_IV"]).delta(row["Selected_Option_Type"]),axis =1)       
        
        delta_hedge.loc[new_strip & (delta_hedge["wndw"]==wndw["wndw"].iloc[-1]), "strp_used_delta"] = (delta_hedge["Fwd_Level_t"]/delta_hedge["Underlier_Settle_t"])*(delta_hedge["opt_used_delta"] * delta_hedge["Units"])
        delta_hedge.loc[new_strip & (delta_hedge["wndw"]==wndw["wndw"].iloc[-1]), "Exec_delta"] = delta_hedge["strp_used_delta"] * self.cfg["UNDRLYNG_STRAT_DHI"][strat-1]
        delta_hedge.loc[new_strip & (delta_hedge["wndw"]==wndw["wndw"].iloc[-1]), "Used_Dh_Exec"] = delta_hedge["Underlier_Settle_t"]
        if not (self.base_date_flag):
            strip_delta_con1 = ((delta_hedge["DEWIT"]=="EDSP") | (delta_hedge["wndw"]==wndw["wndw"].iloc[-1])) & (self.run_dt == delta_hedge["Expiry"])
            strip_delta_con2 = (delta_hedge['Dh_Obs']=="N/A") & (delta_hedge["wndw"]==wndw["wndw"].iloc[0])
            strip_delta_con3 = (delta_hedge['Dh_Obs']=="N/A") & (delta_hedge["wndw"]!=wndw["wndw"].iloc[0])
            strip_delta_con5 = ~(strip_delta_con1 | strip_delta_con2 |strip_delta_con3)
            delta_hedge.loc[~new_strip & strip_delta_con5,"opt_used_delta"] = delta_hedge.loc[~new_strip & strip_delta_con5].apply(lambda row: BlackScholes(S=float(row["Dh_Obs"] if row["Dh_Obs"] !="N/A" else np.nan),
                                               K= row["Strike"], T = float(row["bus_yrs_expry_t"]+row["Exec_time"]), sigma = self.cfg["UNDRLYNG_STRAT_VAF"][strat-1]*row['Option_IV_t-1']).delta(row["Selected_Option_Type"]),axis =1)       
        
            delta_hedge.loc[~new_strip & strip_delta_con1, "strp_used_delta"] = 0
            delta_hedge.loc[~new_strip & strip_delta_con2, "strp_used_delta"] =  delta_hedge['strp_used_delta_t-1']
            delta_hedge.loc[~new_strip & strip_delta_con5, "strp_used_delta"] = (delta_hedge['Fwd_Level_t-1']/delta_hedge['Underlier_Settle_t-1'])*(delta_hedge["opt_used_delta"] * delta_hedge["Units"])
            
            delta_hedge.loc[~new_strip & strip_delta_con3,"strp_used_delta"] = delta_hedge["strp_used_delta"].shift(1)
             # strip used delta condition is remaining for expiry date
            Exec_delta_con2 = (delta_hedge["DEF"]==0)
            Used_Dh_Exec_con2 = (delta_hedge["DEF"]==0) & (delta_hedge["DOWIT"]!="MtM")
            delta_hedge.loc[~new_strip & (~Exec_delta_con2), "Exec_delta"] = delta_hedge["strp_used_delta"] * self.cfg["UNDRLYNG_STRAT_DHI"][strat-1]
            delta_hedge.loc[~new_strip & Exec_delta_con2 & (delta_hedge["wndw"]!=wndw["wndw"].iloc[0]),"Exec_delta"] = delta_hedge["Exec_delta"].shift(1)
            delta_hedge.loc[~new_strip & Exec_delta_con2 & (delta_hedge["wndw"]==wndw["wndw"].iloc[0]),"Exec_delta"] = delta_hedge["Exec_delta_t-1"]
            
            delta_hedge.loc[~new_strip & (~Used_Dh_Exec_con2), "Used_Dh_Exec"] = delta_hedge.loc[~Used_Dh_Exec_con2, "Dh_Exec"] 
            delta_hedge.loc[~new_strip & Used_Dh_Exec_con2,"Used_Dh_Exec"] = delta_hedge["Used_Dh_Exec"].shift(1) 
        
       
            ticker = self.cfg['RefUndDataDbMapping']['ticker']
            DCS_tm1 = self.array_extrapolation(self.cfg['DeltaCostCharges'],self.cfg['DeltaCostRef'],self.master_data['Ref_Und_Price_Data'].loc[self.master_data['Ref_Und_Price_Data']["Date"] ==self.run_dt_prev,ticker].iloc[0])
            DCS = self.array_extrapolation(self.cfg['DeltaCostCharges'],self.cfg['DeltaCostRef'],self.master_data['Ref_Und_Price_Data'].loc[self.master_data['Ref_Und_Price_Data']["Date"] ==self.run_dt,ticker].iloc[0])
            delta_cost_con1 = (delta_hedge["wndw"]==wndw["wndw"].iloc[0]) & (delta_hedge["Trade_Start_Date"] != self.run_dt) 
            delta_cost_con2 = ~(delta_cost_con1) & (delta_hedge["Trade_Start_Date"] != self.run_dt)
            delta_hedge.loc[delta_cost_con1,"Delta_Cst"] = DCS* abs(delta_hedge["Exec_delta"]- delta_hedge['Exec_delta_t-1'])    
            delta_hedge.loc[delta_cost_con2,"Delta_Cst"] = DCS* abs(delta_hedge["Exec_delta"]-delta_hedge["Exec_delta"].shift(1))
            delta_hedge.loc[(delta_hedge['Trade_Start_Date']==self.run_dt_prev)&((delta_hedge["wndw"]==wndw["wndw"].iloc[0])),"Delta_Cst"] += DCS_tm1 * abs(delta_hedge['Exec_delta_t-1'])
            delta_hedge.loc[delta_cost_con1, "Delta_GL"] =  -delta_hedge['Exec_delta_t-1']*(
                                                            delta_hedge.loc[delta_cost_con1,"Used_Dh_Exec"]-  delta_hedge['Used_Dh_Exec_t-1']) - delta_hedge.loc[delta_cost_con1,"Delta_Cst"]
            delta_hedge.loc[delta_cost_con2, "Delta_GL"] = -delta_hedge["Exec_delta"].shift(1)*(
                                                            delta_hedge.loc[delta_cost_con2,"Used_Dh_Exec"]- delta_hedge["Used_Dh_Exec"].shift(1)) - delta_hedge.loc[delta_cost_con2,"Delta_Cst"]
           
            # delta_hedge["Option_GL"] = delta_hedge["Units"]*self.cfg["UndStrategyInfo"][f"{strat}"]["UNDRLYNG_STRAT_OPI"]
            delta_hedge["Total_DeltaPnl"] = delta_hedge.groupby("Trade_Start_Date")['Delta_GL'].transform("sum")
        if self.base_date_flag:
            delta_hedge["Total_DeltaPnl"] =0
        lastwnd = delta_hedge.loc[delta_hedge["wndw"].astype(int)== int(wndw['wndw'].iloc[-1]), ["Trade_Start_Date","strp_used_delta","Exec_delta","Used_Dh_Exec"]]
        data = data.merge(lastwnd,on="Trade_Start_Date",how="left")
        data.rename(columns={"strp_used_delta": "strp_used_delta_lastwnd", "Exec_delta":"Exec_delta_lastwnd","Used_Dh_Exec":"Used_Dh_Exec_lastwnd"},inplace=True)
        data.drop(['key'],axis=1,inplace=True) 
        return data, delta_hedge


    def _make_json_safe(self,obj):
        if isinstance(obj, pd.Timestamp):
            return obj.strftime('%Y-%m-%d')
        elif isinstance(obj, dict):
            return {k:self._make_json_safe(v) for k,v in obj.items()}
        elif isinstance(obj, list):
            return [self._make_json_safe(v) for v in obj]
        else:
            return obj
        
    def serialize_daily_state(self):
        ds_data = {}
        for item in self.cfg['DailyStateItems']:
            if item == 'Combined_Option_Package':
                self.master_data[item]= self.master_data[item].drop(columns=["level_0","index"],errors="ignore").reset_index(drop=True)
                ds_data[item] = df_to_dict(self.master_data[item])
            else:
                ds_data[item] = self.master_data[item]
        
        ds = {self.ticker:{self.run_dt.strftime('%Y-%m-%d'):ds_data}}
       
        with open(BASE_DIR / f"daily_states/{self.ticker}/DS_{self.ticker}_{self.run_dt.strftime('%Y-%m-%d')}.json",'w') as _out:
            json.dump(self._make_json_safe(ds), _out, indent=4)
    
    def _deserialize_daily_state(self):
        with open(BASE_DIR / f"daily_states/{self.ticker}/DS_{self.ticker}_{self.run_dt_prev.strftime('%Y-%m-%d')}.json",'r') as _in:    
            ds_prev = json.load(_in)
        ds_prev = ds_prev[self.ticker][self.run_dt_prev.strftime('%Y-%m-%d')]
        for item in self.cfg['DailyStateItems']:
            if item == 'Combined_Option_Package':
                ds_prev[item] = dict_to_df(ds_prev[item])
        
        return ds_prev
    
    @staticmethod
    def _format_excel_output(writer, sheet_name, df):
        worksheet = writer.sheets[sheet_name]
        worksheet.set_zoom(80)

        # Autofit columns
        for i, col in enumerate(df.columns):
            width = max(df[col].fillna('').astype(str).map(len).max(), len(col)) + 1
            worksheet.set_column(i, i, width)
    
    def serialize_recon_data(self):
        df = pd.read_excel(BASE_DIR / f"recon_data/{self.ticker}/Index_Levels.xlsx",index_col=[0],sheet_name = "Levels")
        df.at[self.run_dt,'Levels'] = self.master_data['idx_level']
        df.to_excel(BASE_DIR / f"recon_data/{self.ticker}/Index_Levels.xlsx",sheet_name = "Levels")
        with pd.ExcelWriter(BASE_DIR / f"recon_data/{self.ticker}/recon_data_{self.ticker}_{self.run_dt.strftime('%Y-%m-%d')}.xlsx",date_format='yyyy-mm-dd',datetime_format='yyyy-mm-dd',engine='xlsxwriter') as writer:
            for item in self.cfg['ReconDataItems']:
                if item == 'Index':
                    index_recon_df = pd.DataFrame({'Date':[self.run_dt],
                                                                                                
                                                   'Index':[self.master_data['idx_level']]})
                    index_recon_df.to_excel(writer,sheet_name=item,index=False,freeze_panes=(1,1))
                    self._format_excel_output(writer,item,index_recon_df)

                elif item == 'Index Comp':
                    if self.base_date_flag:
                        index_comp_recon_df = pd.DataFrame({'Date': [self.run_dt],
                                                            'Index_tm1' :[ 100],
                                                     'Delta_Pnl' : [self.master_data["Delta_pnl"]],
                                                     'Vega_Pnl': [self.master_data["vega_pnl"]],
                                                     'Option_Pnl' : [self.master_data["option_pnl"]]
                                                     }
                            )
                    else:
                        index_comp_recon_df = pd.DataFrame({'Date': [self.run_dt],
                                                            'Index_tm1' :[self.ds_prev["idx_level"] ],
                                                            'Delta_Pnl' : [self.master_data["Delta_pnl"]],
                                                     'Vega_Pnl': [self.master_data["vega_pnl"]],
                                                     'Option_Pnl' : [self.master_data["option_pnl"]]
                                            }
                        )
                    
                    index_comp_recon_df.to_excel(writer,sheet_name=item,index=False,freeze_panes=(1,1))
                elif isinstance(self.master_data[item],dict):
                    for _date in self.master_data[item]:
                        self.master_data[item][_date].to_excel(writer,f"{item}_{_date}",index=False)
                        self._format_excel_output(writer,f"{item}_{_date}",self.master_data[item][_date])
                        
                else:
                    self.master_data[item].to_excel(writer,sheet_name=item,index=False,freeze_panes=(1,1))
                    self._format_excel_output(writer,item,self.master_data[item])