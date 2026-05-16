from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (
    User, ClientProfile, MasterProfile, Specialization,
    PortfolioItem, HeritageCategory, Order, OrderAttachment,
    Tender, Bid, Estimate, WorkCategory, WorkItem, WorkPhotoReport,
    MaterialCategory, MaterialItem, WorkMaterialUsage,
    Payment, ProjectBalance, Document, AuditLog,
)


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ['username', 'email', 'role', 'is_verified', 'is_staff']
    list_filter = ['role', 'is_verified', 'is_staff']
    fieldsets = UserAdmin.fieldsets + (
        ('RESTORA', {'fields': ('role', 'phone', 'is_verified', 'avatar')}),
    )


@admin.register(ClientProfile)
class ClientProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'entity_type', 'is_profile_complete']
    list_filter = ['entity_type', 'is_profile_complete']


@admin.register(MasterProfile)
class MasterProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'full_name', 'legal_status', 'rating', 'is_profile_complete', 'is_verified']
    list_filter = ['legal_status', 'is_profile_complete']

    def is_verified(self, obj):
        return obj.user.is_verified
    is_verified.boolean = True


@admin.register(Specialization)
class SpecializationAdmin(admin.ModelAdmin):
    list_display = ['code', 'name']


@admin.register(HeritageCategory)
class HeritageCategoryAdmin(admin.ModelAdmin):
    list_display = ['code', 'name']


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['code', 'title', 'client', 'status', 'manager', 'created_at']
    list_filter = ['status', 'heritage_category']
    search_fields = ['code', 'title', 'object_address']


@admin.register(Tender)
class TenderAdmin(admin.ModelAdmin):
    list_display = ['code', 'title', 'status', 'created_by', 'created_at']
    list_filter = ['status']


@admin.register(Bid)
class BidAdmin(admin.ModelAdmin):
    list_display = ['tender', 'master', 'status', 'total_amount', 'submitted_at']
    list_filter = ['status']


@admin.register(WorkItem)
class WorkItemAdmin(admin.ModelAdmin):
    list_display = ['name', 'estimate', 'category', 'status', 'total_amount']
    list_filter = ['status', 'category']


@admin.register(MaterialItem)
class MaterialItemAdmin(admin.ModelAdmin):
    list_display = ['name', 'estimate', 'category', 'status', 'quantity_planned', 'quantity_consumed']
    list_filter = ['status', 'category']


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['code', 'payment_type', 'amount', 'status', 'order']
    list_filter = ['payment_type', 'status']


@admin.register(ProjectBalance)
class ProjectBalanceAdmin(admin.ModelAdmin):
    list_display = ['order', 'deposited', 'paid_out', 'held', 'available']


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ['code', 'document_type', 'order', 'generated_at']
    list_filter = ['document_type']


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ['event', 'user', 'object_repr', 'timestamp']
    list_filter = ['event']
    readonly_fields = ['event', 'user', 'object_repr', 'payload', 'timestamp', 'ip_address']


admin.site.register(PortfolioItem)
admin.site.register(OrderAttachment)
admin.site.register(Estimate)
admin.site.register(WorkCategory)
admin.site.register(WorkPhotoReport)
admin.site.register(MaterialCategory)
admin.site.register(WorkMaterialUsage)
