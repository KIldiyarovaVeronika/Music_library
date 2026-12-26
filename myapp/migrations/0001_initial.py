from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='Album',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=150, verbose_name='Название альбома')),
                ('artist', models.CharField(max_length=100, verbose_name='Исполнитель')),
                ('year', models.PositiveIntegerField(verbose_name='Год выпуска')),
                ('genre', models.CharField(max_length=80, verbose_name='Жанр')),
            ],
            options={
                'verbose_name': 'Музыкальный альбом',
                'verbose_name_plural': 'Музыкальные альбомы',
                'constraints': [models.UniqueConstraint(fields=('title', 'artist', 'year', 'genre'), name='unique_album')],
            },
        ),
    ]
