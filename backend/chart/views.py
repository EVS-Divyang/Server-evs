from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status
from datetime import timedelta
from django.conf import settings
from rest_framework.permissions import IsAuthenticated


import os
import pandas as pd

class ChartLogic(APIView):
   
    permission_classes=[IsAuthenticated]


    def get(self, request):
        period = request.query_params.get("period", "ALL")

        file_path = os.path.join(
            settings.BASE_DIR,
            "evs_modules", "Derivative", "recon_data", "BAEIVOLE", "Index_Levels.xlsx"
        )

       
        df = pd.read_excel(file_path)

        
        data = df.to_dict(orient="records")

       
        for row in data:
            if not isinstance(row["date"], pd.Timestamp):
                row["date"] = pd.to_datetime(row["date"])

        last_date = data[-1]["date"]

        if period != "ALL":
            if period == "6M":
                cutoff = last_date - timedelta(days=180)
            elif period == "1Y":
                cutoff = last_date - timedelta(days=365)
            elif period == "5Y":
                cutoff = last_date - timedelta(days=365*5)
            else:
                return Response(
                    {"error": "Invalid period"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            data = [row for row in data if row["date"] >= cutoff]

        response = [
            {
                "Dates": row["date"].strftime("%Y-%m-%d"),
                "Scenario 3": row["Levels"]
            }
            for row in data
        ]

        return Response(response, status=status.HTTP_200_OK)