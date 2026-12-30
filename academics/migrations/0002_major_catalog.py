from django.db import migrations, models
import django.db.models.deletion


def migrate_existing_majors(apps, schema_editor):
    Student = apps.get_model('academics', 'Student')
    Major = apps.get_model('academics', 'Major')
    for student in Student.objects.exclude(major='').iterator():
        major, _ = Major.objects.get_or_create(college_id=student.college_id, name=student.major.strip())
        student.major_ref_id = major.pk
        student.save(update_fields=['major_ref'])


def restore_major_names(apps, schema_editor):
    Student = apps.get_model('academics', 'Student')
    Major = apps.get_model('academics', 'Major')
    for student in Student.objects.select_related('major_ref').iterator():
        if student.major_ref_id:
            student.major = student.major_ref.name
            student.save(update_fields=['major'])


class Migration(migrations.Migration):
    dependencies = [('academics', '0001_initial')]
    operations = [
        migrations.CreateModel(
            name='Major',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100)),
                ('code', models.CharField(blank=True, max_length=30)),
                ('description', models.CharField(blank=True, max_length=255)),
                ('college', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='majors', to='academics.college')),
            ],
            options={'ordering': ['college__name', 'name']},
        ),
        migrations.AddConstraint(model_name='major', constraint=models.UniqueConstraint(fields=('college', 'name'), name='unique_major_per_college')),
        migrations.AddField(
            model_name='student', name='major_ref',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='students', to='academics.major'),
        ),
        migrations.RunPython(migrate_existing_majors, restore_major_names),
        migrations.RemoveField(model_name='student', name='major'),
        migrations.RenameField(model_name='student', old_name='major_ref', new_name='major'),
    ]
