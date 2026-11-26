from datetime import date, datetime, timedelta
from django.core.management.base import BaseCommand, CommandError
from gestion_contable.services.uf_service import sincronizar_uf


class Command(BaseCommand):
    help = "Sincroniza los valores de UF desde el Banco Central de Chile."

    def add_arguments(self, parser):
        parser.add_argument("--desde", type=str, help="Fecha inicial YYYY-MM-DD")
        parser.add_argument("--hasta", type=str, help="Fecha final YYYY-MM-DD")

    def handle(self, *args, **options):
        try:
            inicio = datetime.strptime(options["desde"], "%Y-%m-%d").date() if options["desde"] else date.today() - timedelta(days=3)
            fin = datetime.strptime(options["hasta"], "%Y-%m-%d").date() if options["hasta"] else date.today()
        except ValueError as exc:
            raise CommandError("Las fechas deben utilizar YYYY-MM-DD.") from exc
        if inicio > fin:
            raise CommandError("La fecha inicial no puede superar la final.")
        try:
            resultados = sincronizar_uf(inicio, fin)
        except Exception as exc:
            raise CommandError(f"Error al sincronizar UF: {exc}") from exc
        creados = sum(r["creado"] for r in resultados)
        actualizados = sum(r["actualizado"] for r in resultados)
        sin_cambios = len(resultados) - creados - actualizados
        self.stdout.write(self.style.SUCCESS(f"UF: {creados} creados, {actualizados} actualizados, {sin_cambios} sin cambios."))
