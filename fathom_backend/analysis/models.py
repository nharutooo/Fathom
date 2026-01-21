from django.db import models

# Create your models here.
class CacheEntry(models.Model):
    """
    キャッシュテーブルの中身を管理画面で見るための「仮初めのモデル」
    """
    cache_key = models.CharField(max_length=255, primary_key=True)
    value = models.TextField()
    expires = models.DateTimeField()

    class Meta:
        # さっきコマンドで作ったテーブル名を指定
        db_table = 'fathom_cache_table'
        # Djangoに「このテーブルは管理しなくていいよ（既にあるから）」と伝える
        managed = False 
        verbose_name = 'キャッシュデータ'
        verbose_name_plural = 'キャッシュデータ一覧'