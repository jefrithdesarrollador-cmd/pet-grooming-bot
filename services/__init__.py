"""
Capa de servicios — lógica de negocio del sistema de agendamiento.

Los servicios dependen de DatabaseInterface (no de SheetsDB directamente),
lo que permite inyectar cualquier implementación concreta y facilita
las pruebas unitarias con mocks.
"""
