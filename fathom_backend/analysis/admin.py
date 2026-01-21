from django.contrib import admin
from .models import CacheEntry
@admin.register(CacheEntry)
class CacheEntryAdmin(admin.ModelAdmin):
    list_display = ('cache_key', 'expires') # 一覧に出す項目
    readonly_fields = ('cache_key', 'value', 'expires') # 誤って編集しないように読み取り専用にする
    
    # 新規作成ボタンなどを消して「見るだけ」にする
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False