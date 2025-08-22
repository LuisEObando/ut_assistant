from django.db import models

class RuleDocument(models.Model):
    title = models.CharField(max_length=200)
    version = models.CharField(max_length=50, default="WFDF")
    lang = models.CharField(max_length=5, default="es")
    source_url = models.URLField(blank=True)
    checksum = models.CharField(max_length=64, blank=True)

    def __str__(self):
        return f"{self.title} ({self.lang})"


class RuleChunk(models.Model):
    document = models.ForeignKey(RuleDocument, on_delete=models.CASCADE,
                                 related_name="chunks")
    rule_number = models.CharField(max_length=30)
    heading = models.CharField(max_length=200, blank=True)
    text = models.TextField()

    def __str__(self):
        return f"{self.rule_number}: {self.heading or self.text[:40]}"
