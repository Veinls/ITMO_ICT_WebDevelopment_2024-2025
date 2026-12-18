from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import CarForm, OwnerForm
from .models import Car, Owner


def owners(request):
    return render(request, "registry/owners.html", {"owners": Owner.objects.all()})


def owner_detail(request, pk):
    owner = get_object_or_404(Owner, pk=pk)
    return render(request, "registry/owner.html", {"owner": owner})


def owner_create(request):
    form = OwnerForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("owners")
    return render(request, "registry/form.html", {"form": form, "title": "Создать владельца"})


class CarList(ListView):
    model = Car
    template_name = "registry/cars.html"


class CarDetail(DetailView):
    model = Car
    template_name = "registry/car.html"


class CarCreate(CreateView):
    model = Car
    form_class = CarForm
    template_name = "registry/form.html"
    success_url = reverse_lazy("cars")


class CarUpdate(UpdateView):
    model = Car
    form_class = CarForm
    template_name = "registry/form.html"
    success_url = reverse_lazy("cars")


class CarDelete(DeleteView):
    model = Car
    template_name = "registry/confirm.html"
    success_url = reverse_lazy("cars")
