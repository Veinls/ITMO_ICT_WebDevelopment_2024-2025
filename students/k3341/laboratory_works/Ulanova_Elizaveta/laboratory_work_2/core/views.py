from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q, Sum
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import DetailView, ListView

from .forms import RegistrationForm, ReservationForm, ReviewForm
from .models import Country, Expedition, Reservation, Review
from .services import (
    change_reservation_status,
    create_reservation,
    delete_reservation,
    update_reservation,
)


class ExpeditionList(ListView):
    template_name = "core/catalog.html"
    context_object_name = "expeditions"
    paginate_by = 6

    def get_queryset(self):
        tours = (
            Expedition.objects.filter(is_active=True)
            .select_related("country", "agency")
            .annotate(
                confirmed_participants=Coalesce(
                    Sum(
                        "reservations__participants_count",
                        filter=Q(reservations__status=Reservation.CONFIRMED),
                    ),
                    0,
                )
            )
        )
        state = self.request.GET.get("state", "upcoming")
        if state == "completed":
            tours = tours.filter(end_date__lt=timezone.localdate())
        elif state != "all":
            tours = tours.filter(start_date__gt=timezone.localdate())
        query = self.request.GET.get("q", "").strip()
        if query:
            tours = tours.filter(title__icontains=query)
        country = self.request.GET.get("country", "")
        if country.isascii() and country.isdigit():
            tours = tours.filter(country_id=int(country))
        return tours.order_by("start_date", "pk")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = self.request.GET.copy()
        params.pop("page", None)
        context.update(countries=Country.objects.all(), querystring=params.urlencode())
        return context

    def paginate_queryset(self, queryset, page_size):
        paginator = self.get_paginator(queryset, page_size)
        page = paginator.get_page(self.request.GET.get("page", 1))
        return paginator, page, page.object_list, page.has_other_pages()


class ExpeditionDetail(DetailView):
    model = Expedition
    template_name = "core/detail.html"
    context_object_name = "expedition"

    def get_queryset(self):
        return (
            Expedition.objects.filter(is_active=True)
            .select_related("country", "agency")
            .prefetch_related("reservations__review", "reservations__user")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        reservations = self.object.reservations.all()
        reviews = [r.review for r in reservations if hasattr(r, "review")]
        active = eligible = None
        if self.request.user.is_authenticated:
            active = next(
                (
                    r
                    for r in reservations
                    if r.user_id == self.request.user.pk
                    and r.status in (Reservation.PENDING, Reservation.CONFIRMED)
                ),
                None,
            )
            eligible = next(
                (
                    r
                    for r in reservations
                    if r.user_id == self.request.user.pk
                    and r.status == Reservation.CONFIRMED
                    and r.expedition.end_date < timezone.localdate()
                    and not hasattr(r, "review")
                ),
                None,
            )
        context.update(
            reviews=reviews,
            active=active,
            eligible=eligible,
            booking_open=self.object.start_date > timezone.localdate(),
        )
        return context


def register(request):
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        return redirect("account")
    return render(request, "core/form.html", {"form": form, "title": "Регистрация"})


@login_required
def account(request):
    reservations = request.user.reservations.select_related("expedition__country", "review")
    return render(
        request, "core/account.html", {"reservations": reservations, "today": timezone.localdate()}
    )


@login_required
def reserve(request, slug):
    expedition = get_object_or_404(Expedition, slug=slug, is_active=True)
    if expedition.start_date <= timezone.localdate():
        raise PermissionDenied
    form = ReservationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            create_reservation(expedition.pk, request.user, form.cleaned_data)
            messages.success(request, "Заявка создана.")
            return redirect("account")
        except (ValidationError, IntegrityError) as error:
            form.add_error(
                None,
                error if isinstance(error, ValidationError) else "У вас уже есть активная заявка.",
            )
    return render(
        request,
        "core/form.html",
        {"form": form, "title": "Бронирование", "subtitle": expedition.title},
    )


@login_required
def reservation_edit(request, pk):
    item = get_object_or_404(Reservation, pk=pk, user=request.user)
    if item.status != Reservation.PENDING or item.expedition.start_date <= timezone.localdate():
        raise PermissionDenied
    form = ReservationForm(request.POST or None, instance=item)
    if request.method == "POST" and form.is_valid():
        try:
            update_reservation(pk, request.user, form.cleaned_data)
            return redirect("account")
        except (ValidationError, Reservation.DoesNotExist) as error:
            form.add_error(None, str(error))
    return render(request, "core/form.html", {"form": form, "title": "Изменить заявку"})


@login_required
def reservation_delete(request, pk):
    item = get_object_or_404(Reservation, pk=pk, user=request.user)
    if item.status != Reservation.PENDING or item.expedition.start_date <= timezone.localdate():
        raise PermissionDenied
    if request.method == "POST":
        try:
            delete_reservation(pk, request.user)
        except (ValidationError, Reservation.DoesNotExist) as error:
            messages.error(request, str(error))
        return redirect("account")
    return render(request, "core/confirm.html", {"title": "Удалить заявку?", "item": item})


@login_required
def reservation_cancel(request, pk):
    item = get_object_or_404(Reservation, pk=pk, user=request.user)
    if (
        item.status not in (Reservation.PENDING, Reservation.CONFIRMED)
        or item.expedition.start_date <= timezone.localdate()
    ):
        raise PermissionDenied
    if request.method == "POST":
        try:
            change_reservation_status(pk, Reservation.CANCELLED, request.user)
        except (ValidationError, Reservation.DoesNotExist) as error:
            messages.error(request, str(error))
        return redirect("account")
    return render(request, "core/confirm.html", {"title": "Отменить заявку?", "item": item})


@login_required
def review_create(request, pk):
    item = get_object_or_404(
        Reservation.objects.select_related("expedition"), pk=pk, user=request.user
    )
    if (
        item.status != Reservation.CONFIRMED
        or item.expedition.end_date >= timezone.localdate()
        or Review.objects.filter(reservation=item).exists()
    ):
        raise PermissionDenied
    form = ReviewForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                Expedition.objects.select_for_update().get(pk=item.expedition_id)
                locked = (
                    Reservation.objects.select_for_update()
                    .select_related("expedition")
                    .get(pk=pk, user=request.user)
                )
                review = form.save(commit=False)
                review.reservation = locked
                review.expedition_start_date = locked.expedition.start_date
                review.expedition_end_date = locked.expedition.end_date
                review.full_clean()
                review.save()
            return redirect("expedition_detail", slug=item.expedition.slug)
        except (ValidationError, IntegrityError, Reservation.DoesNotExist):
            form.add_error(None, "Не удалось сохранить отзыв.")
    return render(request, "core/form.html", {"form": form, "title": "Отзыв"})


def require_staff(user):
    if not user.is_staff:
        raise PermissionDenied


@login_required
def management(request):
    require_staff(request.user)
    items = Reservation.objects.select_related("user", "expedition")
    return render(
        request, "core/management.html", {"reservations": items, "today": timezone.localdate()}
    )


@login_required
@require_POST
def management_confirm(request, pk):
    require_staff(request.user)
    get_object_or_404(Reservation, pk=pk)
    try:
        change_reservation_status(pk, Reservation.CONFIRMED, request.user)
        messages.success(request, "Заявка подтверждена.")
    except (ValidationError, Reservation.DoesNotExist) as error:
        messages.error(request, str(error))
    return redirect("management")


@login_required
def sales(request):
    require_staff(request.user)
    items = Reservation.objects.filter(status=Reservation.CONFIRMED).select_related(
        "user", "expedition__country"
    )
    country = request.GET.get("country", "")
    if country.isascii() and country.isdigit():
        items = items.filter(expedition__country_id=int(country))
    items = items.order_by("expedition__country__name", "expedition__title", "pk")
    return render(
        request, "core/sales.html", {"reservations": items, "countries": Country.objects.all()}
    )
