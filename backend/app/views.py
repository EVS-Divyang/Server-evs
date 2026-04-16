from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.http import StreamingHttpResponse,HttpResponse
import uuid
from .my_script import run_backtest
from evs_modules.index_calc_engine_excel import run_index_generator
from rest_framework.permissions import IsAuthenticated



Strategy_Parameters={
            
        "Index_Family":["Index_Family1","Index_Family2","Index_Family3"],
        "Calc_Holiday_Calender":["NYSE","CME","NASDAQ","LSE","NASDAQ","Hong Kong Stock Exchange"],
        "Index_Currency":["USD","GBP","EUR","JPY","AUD"],
        "Trading_Holiday_Calendar":["NYSE","CME","NASDAQ","LSE","NASDAQ","Hong Kong Stock Exchange"],
        "Return_Type":["Total Return","Net Total Return","Price Return","Excess Return"]
            
        }


Strategy_Builder={
            
            "Strategy_type":["Factor","Thematic","CustomStrategy1"],
            "Reference_to_Existing_Ticker":["Index 1","Index 2","Index 3"]
        }
        
Weights_Calculation={
            
        "Weights_Calculation":["Equal Weight","FM Cap Weight","Market Cap Weight","Factor Weight"],
        "Optimization_Technique":["Wights Resdistribution","Mean Variance","Minimum Variance"]
            
        }
        
Backtest_Parameters={
            
             "Target_Selection":["Top","Top Quartile","Top Quintile 3"]
            
        }


JOB_PARAMS={}

Derivatives = {
    "Strategy_Parameters": {
        "Index_Family": ["Custom Family 1", "Custom Family 2"],
        "Calc_Holiday_Calender": ["NYSE", "CME", "NASDAQ", "LSE", "Hong Kong Stock Exchange"],
        "Index_Currency": ["USD", "GBP", "EUR", "JPY", "AUD"],
        "Trading_Holiday_Calendar": ["NYSE", "CME", "NASDAQ", "LSE", "Hong Kong Stock Exchange"]
    },

    "Option_Selection": {
        "Calc_of_Forward": ["Put Call Parity", "Spot Before Close", "Spot Intra Day Obs"],
        "Calc_of_Full_Vol": ["VIX Method", "Average of Implied Vol"],
        "Selection_Method": ["Moneyness", "Delta"],
        "Flat_Vol_Method": ["VIX Method", "Average of Implied Vol", "Intra Day VIX", "Last available VIX"],
        "Units_Calculation": ["Using Forward", "Using Vega Notional", "Other Greeks Logics"]
    },

    "PnL_Calculation": {
        "Option_PnL": ["Lookback", "Twap", "POT"],
        "Delta_PnL": ["Lookback", "Twap", "POT"],
        "Delta_Cost": ["Lookback", "Twap", "POT"]
    }
}

class StrategyParamsAPIView(APIView):
    
    permission_classes=[IsAuthenticated]


    def get(self,request,section):
        
        if section=="Strategy_Parameters":
            return Response(Strategy_Parameters,status=status.HTTP_200_OK)
        
        if section=="Strategy_Builder":
            return Response(Strategy_Builder,status=status.HTTP_200_OK)
        
        if section=="Weights_Calculation":
            return Response(Weights_Calculation,status=status.HTTP_200_OK)
        
        if section=="Backtest_Parameters":
            return Response(Backtest_Parameters,status=status.HTTP_200_OK)
             
            
        
        return Response({"error":"Invalid section"},status=status.HTTP_400_BAD_REQUEST)
            

    
        
    def post(self,request):
        
        
        params=request.data
        print(params)
        
        job_id=str(uuid.uuid4())
        
        JOB_PARAMS[job_id]=params
        
       
        
        return Response({
            "job_id":job_id,
            "status": "started"
        })
        

    
def stream_logs(request,job_id):
        
    if job_id not in JOB_PARAMS:
        return HttpResponse("Invalid Job_id",status=400)

    params=JOB_PARAMS[job_id]

    def event_stream():

        for message in run_index_generator():
            yield f"data: {message}\n\n"

    response=StreamingHttpResponse(
        event_stream(),
        content_type="text/event-stream"
    )


    response["Cache-Control"]="no-cache"
    response["Access-Control-Allow-Origin"]="*"
    return response
    
        
class DerivativesParam(APIView):
    
    permission_classes=[IsAuthenticated]

    


    def get(self,request,section):
        
        if section=="Strategy_Parameters":
            return Response(Derivatives["Strategy_Parameters"],status=status.HTTP_200_OK)
        
        if section=="Option_Selection":
            return Response(Derivatives["Option_Selection"],status=status.HTTP_200_OK)
        
        if section=="PnL_Calculation":
            return Response(Derivatives["PnL_Calculation"],status=status.HTTP_200_OK)
        
        return Response({"error":"Invalid section"},status=status.HTTP_400_BAD_REQUEST)
    
    def post(self,request):
       
        params=request.data
        print(params)
        job_id=str(uuid.uuid4())
        
        JOB_PARAMS[job_id]=params
        
       
        
        return Response({
            "job_id":job_id,
            "status": "started"
        })
        
        
        
class ReportAPIView(APIView):
    
    permission_classes=[IsAuthenticated]

    def get(self, request, job_id):
        if job_id not in JOB_PARAMS:
            return Response({"error": "Invalid job_id"}, status=status.HTTP_400_BAD_REQUEST)
        
        #chart_logic = ChartLogic(job_id, period)

        return Response("OK", status=status.HTTP_200_OK)

       
        
        