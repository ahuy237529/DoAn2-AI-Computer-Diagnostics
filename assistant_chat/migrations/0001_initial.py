from django.db import migrations,models
import django.db.models.deletion
class Migration(migrations.Migration):
    initial=True
    dependencies=[('support','0001_initial')]
    operations=[migrations.CreateModel(name='ChatTurn',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('request_id',models.UUIDField()),('user_text',models.TextField()),('status',models.CharField(default='pending',max_length=25)),('mode',models.CharField(default='search',max_length=20)),('model_name',models.CharField(blank=True,max_length=150)),('answer',models.JSONField(default=dict)),('sources',models.JSONField(default=list)),('retrieval_query',models.TextField(blank=True)),('latency_ms',models.PositiveIntegerField(default=0)),('created_at',models.DateTimeField(auto_now_add=True)),('incident',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='chat_turns',to='support.incident'))],options={'ordering':['created_at','pk'],'constraints':[models.UniqueConstraint(fields=('incident','request_id'),name='chat_unique_incident_request')]})]
