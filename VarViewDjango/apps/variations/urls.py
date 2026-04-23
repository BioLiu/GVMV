from django.urls import re_path
from . import views
urlpatterns = [
    re_path(r'^variation/create/$', views.VariationAnalysisCreateAPIView.as_view(), name='variation-analysis-create'),
    re_path(r'^variation/retrieve/(?P<task_id>[a-zA-Z0-9-]+)/$', views.VariationAnalysisRetrieveAPIView.as_view(), name='variation-analysis-retrieve'),
]