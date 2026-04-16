from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .pagination import SetPagination
from rest_framework.permissions import IsAuthenticated

class IndexTableAPIView(APIView):
    
    permission_classes=[IsAuthenticated]

    """
    Returns table data for indices
    """
    def get(self, request):
        data = [
    {"id": 1, "ticker": "QUA01", "name": "Quality Global High", "status": "Active", "launch_date": "15-Dec-24", "return_type": "NTR", "version": 1, "owner": "Salil", "last_updated": "12/12/2024 13:19:23 PM"},
    {"id": 2, "ticker": "MOM01", "name": "Momentum US Tech", "status": "Draft", "launch_date": "10-Dec-24", "return_type": "ER", "version": 2, "owner": "Salil", "last_updated": "12/13/2024 09:15:00 AM"},
    {"id": 3, "ticker": "VAL01", "name": "Value Europe Low", "status": "Active", "launch_date": "01-Dec-24", "return_type": "NTR", "version": 1, "owner": "Salil", "last_updated": "12/14/2024 14:20:10 PM"},
    {"id": 4, "ticker": "QUA02", "name": "Quality Emerging", "status": "Awaiting approval", "launch_date": "20-Dec-24", "return_type": "ER", "version": 3, "owner": "Salil", "last_updated": "12/15/2024 11:30:45 AM"},
    {"id": 5, "ticker": "MOM02", "name": "Momentum Japan", "status": "Draft", "launch_date": "05-Jan-25", "return_type": "NTR", "version": 1, "owner": "Salil", "last_updated": "12/16/2024 16:45:12 PM"},
    {"id": 6, "ticker": "VAL02", "name": "Value China Small", "status": "Active", "launch_date": "12-Dec-24", "return_type": "ER", "version": 2, "owner": "Salil", "last_updated": "12/17/2024 10:10:05 AM"},
    {"id": 7, "ticker": "GRW01", "name": "Growth World ESG", "status": "Draft", "launch_date": "18-Dec-24", "return_type": "NTR", "version": 4, "owner": "Salil", "last_updated": "12/18/2024 12:00:00 PM"},
    {"id": 8, "ticker": "GRW02", "name": "Growth US Large", "status": "Active", "launch_date": "22-Dec-24", "return_type": "ER", "version": 1, "owner": "Salil", "last_updated": "12/19/2024 13:25:30 PM"},
    {"id": 9, "ticker": "DIV01", "name": "Dividend Yield Plus", "status": "Awaiting approval", "launch_date": "25-Dec-24", "return_type": "NTR", "version": 2, "owner": "Salil", "last_updated": "12/20/2024 08:45:15 AM"},
    {"id": 10, "ticker": "DIV02", "name": "Dividend Aristocrats", "status": "Draft", "launch_date": "28-Dec-24", "return_type": "ER", "version": 5, "owner": "Salil", "last_updated": "12/21/2024 17:10:22 PM"},
    {"id": 11, "ticker": "VOL01", "name": "Low Volatility US", "status": "Active", "launch_date": "01-Jan-25", "return_type": "NTR", "version": 1, "owner": "Salil", "last_updated": "12/22/2024 14:30:00 PM"},
    {"id": 12, "ticker": "VOL02", "name": "Low Volatility Global", "status": "Draft", "launch_date": "03-Jan-25", "return_type": "ER", "version": 2, "owner": "Salil", "last_updated": "12/23/2024 09:55:10 AM"},
    {"id": 13, "ticker": "SIZE1", "name": "Small Cap Core", "status": "Active", "launch_date": "05-Jan-25", "return_type": "NTR", "version": 3, "owner": "Salil", "last_updated": "12/24/2024 11:15:33 AM"},
    {"id": 14, "ticker": "SIZE2", "name": "Mid Cap Growth", "status": "Awaiting approval", "launch_date": "07-Jan-25", "return_type": "ER", "version": 1, "owner": "Salil", "last_updated": "12/25/2024 15:40:45 PM"},
    {"id": 15, "ticker": "TECH1", "name": "Robotics & AI Index", "status": "Draft", "launch_date": "10-Jan-25", "return_type": "NTR", "version": 2, "owner": "Salil", "last_updated": "12/26/2024 12:20:12 PM"},
    {"id": 16, "ticker": "TECH2", "name": "Cybersecurity Select", "status": "Active", "launch_date": "12-Jan-25", "return_type": "ER", "version": 4, "owner": "Salil", "last_updated": "12/27/2024 10:05:00 AM"},
    {"id": 17, "ticker": "ENE01", "name": "Clean Energy Global", "status": "Draft", "launch_date": "15-Jan-25", "return_type": "NTR", "version": 1, "owner": "Salil", "last_updated": "12/28/2024 14:50:55 AM"},
    {"id": 18, "ticker": "ENE02", "name": "Solar Performance", "status": "Active", "launch_date": "18-Jan-25", "return_type": "ER", "version": 3, "owner": "Salil", "last_updated": "12/29/2024 09:30:15 PM"},
    {"id": 19, "ticker": "HLT01", "name": "Health Care Innovators", "status": "Awaiting approval", "launch_date": "20-Jan-25", "return_type": "NTR", "version": 2, "owner": "Salil", "last_updated": "12/30/2024 11:10:40 AM"},
    {"id": 20, "ticker": "HLT02", "name": "Biotech Breakthroughs", "status": "Draft", "launch_date": "22-Jan-25", "return_type": "ER", "version": 5, "owner": "Salil", "last_updated": "12/31/2024 16:00:22 PM"},
    {"id": 21, "ticker": "FIN01", "name": "Financial Services 50", "status": "Active", "launch_date": "25-Jan-25", "return_type": "NTR", "version": 1, "owner": "Salil", "last_updated": "01/01/2025 13:45:00 PM"},
    {"id": 22, "ticker": "FIN02", "name": "Fintech Disruptors", "status": "Draft", "launch_date": "28-Jan-25", "return_type": "ER", "version": 2, "owner": "Salil", "last_updated": "01/02/2025 10:20:15 AM"},
    {"id": 23, "ticker": "CONS1", "name": "Consumer Staples US", "status": "Active", "launch_date": "30-Jan-25", "return_type": "NTR", "version": 3, "owner": "Salil", "last_updated": "01/03/2025 14:55:33 PM"},
    {"id": 24, "ticker": "CONS2", "name": "Luxury Goods World", "status": "Awaiting approval", "launch_date": "01-Feb-25", "return_type": "ER", "version": 1, "owner": "Salil", "last_updated": "01/04/2025 09:15:45 AM"},
    {"id": 25, "ticker": "IND01", "name": "Industrial Automation", "status": "Draft", "launch_date": "03-Feb-25", "return_type": "NTR", "version": 2, "owner": "Salil", "last_updated": "01/05/2025 12:40:12 PM"},
    {"id": 26, "ticker": "IND02", "name": "Aerospace & Defense", "status": "Active", "launch_date": "05-Feb-25", "return_type": "ER", "version": 4, "owner": "Salil", "last_updated": "01/06/2025 11:05:00 AM"},
    {"id": 27, "ticker": "REIT1", "name": "Real Estate Global", "status": "Draft", "launch_date": "08-Feb-25", "return_type": "NTR", "version": 1, "owner": "Salil", "last_updated": "01/07/2025 15:50:55 PM"},
    {"id": 28, "ticker": "REIT2", "name": "Data Center REITs", "status": "Active", "launch_date": "10-Feb-25", "return_type": "ER", "version": 3, "owner": "Salil", "last_updated": "01/08/2025 10:30:15 AM"},
    {"id": 29, "ticker": "COMM1", "name": "Communication Services", "status": "Awaiting approval", "launch_date": "12-Feb-25", "return_type": "NTR", "version": 2, "owner": "Salil", "last_updated": "01/09/2025 13:10:40 PM"},
    {"id": 30, "ticker": "COMM2", "name": "Social Media Leaders", "status": "Draft", "launch_date": "15-Feb-25", "return_type": "ER", "version": 5, "owner": "Salil", "last_updated": "01/10/2025 16:00:22 PM"},
]
        
        paginator=SetPagination()
        page=paginator.paginate_queryset(data,request)

        return paginator.get_paginated_response(page)


class IndexSnapshotAPIView(APIView):
    """
    Returns index snapshot (details + characteristics)
    """
    
    permission_classes=[IsAuthenticated]
    
    def get(self, request):
        snapshot = {
            "index_details": {
                "index_name": "Index1_test2_PR",
                "ticker": "Index_test2_PR",
                "currency": "USD",
                "return_type": "PR",
                "asset_class": "Equity",
                "launch_date": "28/02/2020",
                "base_date": "25/02/2020"
            },
            "index_characteristics": {
                "num_constituents": 315,
                "mean_market_cap": "15,204.50",
                "largest_market_cap": "29,238.90",
                "smallest_market_cap": "9,374.60",
                "largest_weight": "8.94"
            }
        }

        return Response(snapshot, status=status.HTTP_200_OK)