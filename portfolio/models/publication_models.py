from django.db import models


class Publication(models.Model):
    title = models.CharField(max_length=255)
    url = models.URLField()
    featured = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]

    def __str__(self) -> str:
        return self.title
