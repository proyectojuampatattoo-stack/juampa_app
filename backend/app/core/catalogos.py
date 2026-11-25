#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Catálogos oficiales y únicos de la aplicación Juampa Tattoo.
Todas las vistas, servicios y validaciones deben importar desde aquí.
"""

# === SEXOS ===
SEXOS = ("Mujer", "Hombre", "No Especifico")

# === CIUDADES ===
CIUDADES = ("Coquimbo", "La Serena", "Santiago", "Otra Ciudad")

# === MEDIOS DE CONTACTO ===
MEDIOS_CONTACTO = ("Instagram", "WhatsApp", "Recomendación")

# === ESTILOS DE TATUAJE ===
ESTILOS_TATUAJE = ("Anime", "Tradicional", "Fineline", "Blackwork", "Realismo")

# === TAMANOS DE TATUAJE ===
TAMANOS_TATUAJE = ("Pequeño (<5cm)", "Mediano (5-15cm)", "Grande (>15cm)")

# === ZONAS DEL CUERPO ===
ZONAS_CUERPO = ("Brazo", "Antebrazo", "Pierna", "Espalda", "Pecho", "Costillas")

# === ESTADOS DE CAJA ===
ESTADOS_CAJA = ("Solo cotizando", "Abono pendiente", "Abonado/confirmado", "Cancelado", "Finalizado")

# === BLOQUES HORA ===
BLOQUES_HORA = ("10:00", "13:00", "16:00", "18:00")

# === ESTADOS DE CITA ===
ESTADOS_CITA = ("Agendada", "Reagendada", "Cancelada", "Atendida")

# === TIPOS DE PAGO ===
TIPOS_PAGO = ("Abono", "Saldo", "Nuevo Abono")

# === TIPOS DE MENSAJE DE REACTIVACIÓN ===
TIPOS_MENSAJE_REACTIVACION = (
    "Reactivacion Cotizacion",
    "Recordatorio Dia Previo",
    "Encuesta Satisfaccion",
)

# === MOTIVOS DE DESCRIPCIÓN ===
MOTIVOS_DESCRIPCION = (
    "Cliente no asistió",
    "Reprogramación por cliente",
    "Imprevisto del tatuador",
    "Sin respuesta a confirmación",
    "Abono retenido por reagendamiento excedido",
)

# === ROLES DE USUARIO ===
ROLES_USUARIO = ("dueno", "tatuador")
