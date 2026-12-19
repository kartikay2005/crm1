from django.shortcuts import render


def workspace(request):
    return render(request, "workspace.html")
