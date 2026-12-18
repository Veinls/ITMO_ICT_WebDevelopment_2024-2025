from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.db import transaction
from .models import Agency, Country, Expedition, Reservation, Review
from .services import change_reservation_status


admin.site.register([Agency, Country])


@admin.register(Expedition)
class ExpeditionAdmin(admin.ModelAdmin):
    list_display = ("title", "country", "start_date", "group_capacity")
    prepopulated_fields = {"slug": ("title",)}

    def changeform_view(self, request, object_id=None, form_url="", extra_context=None):
        with transaction.atomic():
            if request.method == "POST" and object_id:
                Expedition.objects.select_for_update().filter(pk=object_id).first()
            return super().changeform_view(request, object_id, form_url, extra_context)


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ("user", "expedition", "participants_count", "status")
    readonly_fields = (
        "user",
        "expedition",
        "participants_count",
        "contact_phone",
        "status",
        "created_at",
        "updated_at",
        "confirmed_at",
        "confirmed_by",
        "confirmed_unit_price",
    )
    actions = ["confirm_selected"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        if not change:
            super().save_model(request, obj, form, change)

    @admin.action(description="Подтвердить заявки")
    def confirm_selected(self, request, queryset):
        for item in queryset:
            try:
                change_reservation_status(item.pk, Reservation.CONFIRMED, request.user)
            except (ValidationError, Reservation.DoesNotExist) as error:
                self.message_user(
                    request, f"Не удалось подтвердить заявку {item.pk}: {error}", messages.ERROR
                )


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("reservation", "rating", "created_at")
    readonly_fields = (
        "reservation",
        "expedition_start_date",
        "expedition_end_date",
        "rating",
        "text",
        "created_at",
    )

    def has_add_permission(self, request):
        return False
