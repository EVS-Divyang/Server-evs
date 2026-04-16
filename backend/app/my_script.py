import time


def run_backtest(params):
    
    n_portfolio=6
    
    yield f" "
    for i in range(n_portfolio):
        
        yield f"{i}/{n_portfolio} portfolios generated"
        time.sleep(0.9)
        
    n_days=6
    
    for i in range(n_portfolio):
        yield f"{i}/{n_days} day index level calculated"
        time.sleep(0.9)
        
    yield f"calculating performance parameters"
    time.sleep(1)
    yield f"completed backtest"
    time.sleep(1)
    yield f"DONE"
    
    
    
    
    
        
        
    
    
    
    