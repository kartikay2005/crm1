from django.http import JsonResponse
from django.urls import path
from django.views.decorators.http import require_safe
from health import health_payload


@require_safe
def liveness(request):
    return JsonResponse(health_payload())


urlpatterns = [path('health/live/', liveness)]
