from django.db import migrations,models
import django.db.models.deletion
class Migration(migrations.Migration):
    initial=True
    dependencies=[('support','0001_initial')]
    operations=[migrations.CreateModel(name='GuidedRun',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('scenario',models.CharField(max_length=50)),('flow_version',models.PositiveIntegerField(default=1)),('answers',models.JSONField(default=list)),('revision',models.PositiveIntegerField(default=0)),('updated_at',models.DateTimeField(auto_now=True)),('incident',models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,related_name='guided_run',to='support.incident'))])]
