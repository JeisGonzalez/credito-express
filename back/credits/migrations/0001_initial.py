import django.core.validators
import django.db.models.deletion
from decimal import Decimal
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='Cliente',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre', models.CharField(max_length=120)),
                ('dni', models.CharField(max_length=30, unique=True, validators=[django.core.validators.RegexValidator('\\A[0-9]+\\Z', 'El DNI debe contener solo dígitos.')])),
            ],
            options={
                'ordering': ['nombre', 'id'],
            },
        ),
        migrations.CreateModel(
            name='SolicitudCredito',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('monto', models.DecimalField(decimal_places=2, max_digits=14, validators=[django.core.validators.MinValueValidator(Decimal('0'))])),
                ('folio', models.CharField(editable=False, max_length=32, null=True, unique=True)),
                ('score', models.PositiveSmallIntegerField(blank=True, null=True)),
                ('estado', models.CharField(choices=[('Pendiente', 'Pendiente'), ('Aprobado', 'Aprobado'), ('Rechazado', 'Rechazado'), ('Observado', 'Observado')], default='Pendiente', max_length=12)),
                ('creada_en', models.DateTimeField(auto_now_add=True)),
                ('fecha_respuesta', models.DateTimeField(blank=True, null=True)),
                ('procesado', models.BooleanField(db_index=True, default=False)),
                ('callback_result', models.JSONField(blank=True, null=True)),
                ('api_retries', models.PositiveIntegerField(default=0)),
                ('evaluando_desde', models.DateTimeField(blank=True, editable=False, null=True)),
                ('cliente', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='solicitudes', to='credits.cliente')),
            ],
            options={
                'ordering': ['-creada_en', '-id'],
                'constraints': [models.CheckConstraint(condition=models.Q(('monto__gte', 0)), name='solicitud_monto_no_negativo'), models.CheckConstraint(condition=models.Q(('score__isnull', True), ('score__lte', 100), _connector='OR'), name='solicitud_score_hasta_100')],
            },
        ),
    ]
