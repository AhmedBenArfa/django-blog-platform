from django.contrib import admin

from .models import Follow, Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "has_avatar", "created_at")
    search_fields = ("user__username", "user__email", "bio")
    list_filter = ("created_at",)
    list_select_related = ("user",)

    @admin.display(boolean=True, description="avatar")
    def has_avatar(self, obj):
        return bool(obj.avatar)


@admin.register(Follow)
class FollowAdmin(admin.ModelAdmin):
    list_display = ("follower", "following", "created_at")
    search_fields = ("follower__username", "following__username")
    list_filter = ("created_at",)
    list_select_related = ("follower", "following")
    raw_id_fields = ("follower", "following")
