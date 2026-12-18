from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import Expedition, Reservation


def _check_booking(expedition: Expedition, participants: int) -> None:
    """Проверяет доступность маршрута и количество мест."""
    if not expedition.is_active or expedition.start_date <= timezone.localdate():
        raise ValidationError("Приём заявок на этот маршрут закрыт.")
    if participants < 1 or participants > expedition.available_places:
        raise ValidationError("Недостаточно свободных мест для указанного числа участников.")


@transaction.atomic
def create_reservation(expedition_id: int, user, data: dict) -> Reservation:
    """Создаёт ожидающую заявку без занятия мест."""
    expedition = Expedition.objects.select_for_update().get(pk=expedition_id)
    _check_booking(expedition, data["participants_count"])
    if Reservation.objects.filter(
        user=user, expedition=expedition, status__in=[Reservation.PENDING, Reservation.CONFIRMED]
    ).exists():
        raise ValidationError("У вас уже есть активная заявка на эту экспедицию.")
    return Reservation.objects.create(user=user, expedition=expedition, **data)


@transaction.atomic
def update_reservation(reservation_id: int, user, data: dict) -> Reservation:
    """Обновляет только собственную ожидающую заявку."""
    expedition_id = Reservation.objects.values_list("expedition_id", flat=True).get(
        pk=reservation_id
    )
    expedition = Expedition.objects.select_for_update().get(pk=expedition_id)
    reservation = Reservation.objects.select_for_update().get(pk=reservation_id, user=user)
    if reservation.status != Reservation.PENDING:
        raise ValidationError("Изменить можно только ожидающую заявку.")
    _check_booking(expedition, data["participants_count"])
    for field in ("participants_count", "contact_phone"):
        setattr(reservation, field, data[field])
    reservation.save(update_fields=["participants_count", "contact_phone", "updated_at"])
    return reservation


@transaction.atomic
def delete_reservation(reservation_id: int, user) -> None:
    """Удаляет только собственную ожидающую заявку."""
    expedition_id = Reservation.objects.values_list("expedition_id", flat=True).get(
        pk=reservation_id
    )
    expedition = Expedition.objects.select_for_update().get(pk=expedition_id)
    reservation = Reservation.objects.select_for_update().get(pk=reservation_id, user=user)
    if reservation.status != Reservation.PENDING:
        raise ValidationError("Удалить можно только ожидающую заявку.")
    if expedition.start_date <= timezone.localdate():
        raise ValidationError("Нельзя удалить заявку после начала экспедиции.")
    reservation.delete()


@transaction.atomic
def change_reservation_status(reservation_id: int, status: str, actor) -> Reservation:
    """Изменяет статус заявки под блокировкой экспедиции и проверяет вместимость."""
    reservation = Reservation.objects.select_related("expedition").get(pk=reservation_id)
    expedition = Expedition.objects.select_for_update().get(pk=reservation.expedition_id)
    reservation = Reservation.objects.select_for_update().get(pk=reservation_id)
    if status == Reservation.CONFIRMED:
        if reservation.status != Reservation.PENDING:
            raise ValidationError("Подтвердить можно только ожидающую заявку.")
        _check_booking(expedition, reservation.participants_count)
        reservation.confirmed_at = timezone.now()
        reservation.confirmed_by = actor
        reservation.confirmed_unit_price = expedition.price
    elif status == Reservation.CANCELLED:
        if reservation.status not in (Reservation.PENDING, Reservation.CONFIRMED):
            raise ValidationError("Заявка уже закрыта.")
        if expedition.start_date <= timezone.localdate():
            raise ValidationError("Нельзя отменить начавшуюся экспедицию.")
    else:
        raise ValidationError("Недопустимый статус.")
    reservation.status = status
    reservation.save(
        update_fields=[
            "status",
            "confirmed_at",
            "confirmed_by",
            "confirmed_unit_price",
            "updated_at",
        ]
    )
    return reservation
