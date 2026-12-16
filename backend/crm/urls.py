from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.urls import path
from django.views.decorators.http import require_safe
from health import health_payload


@require_safe
def liveness(request):
    return JsonResponse(health_payload())


@require_safe
def readiness(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            if cursor.fetchone() != (1,):
                return JsonResponse({'status': 'unavailable'}, status=503)
    except DatabaseError:
        return JsonResponse({'status': 'unavailable'}, status=503)
    return JsonResponse(health_payload())


urlpatterns = [path('health/live/', liveness), path('health/ready/', readiness)]
