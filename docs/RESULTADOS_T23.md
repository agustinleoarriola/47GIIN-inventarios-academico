# T23 · Revisión operativa de reposición

Issue #30 · HU-I3-03 · PB-034/035/036 · estimación original de 5 h. Revisión independiente pendiente en la [PR #43](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/pull/43). Actualización de GitHub Projects pendiente.

Responsable puede aprobar o rechazar solicitudes pendientes y revisar alertas. Administración puede consultar las solicitudes, los eventos y las alertas de su organización. Bartender carece de acceso. La revisión de una alerta permite dejar constancia sin iniciar solicitud o crear una separada. En este último caso se bloquea la materia, se comprueba que no haya otra pendiente y se descuenta del déficit actual la cantidad ya aprobada. El resultado se redondea por envases y debe caber en la alerta revisada. La revisión queda vinculada al actor y una repetición conserva la decisión registrada.

## Verificación

Commit funcional [c3f4cce](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/c3f4cce71b98ad6ba1f4d564dbd569406bbf6240). La [validación integrada](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49118489009) completó 173 pruebas en PostgreSQL 17.12 en 14,257 segundos y las regresiones de navegador existentes. Las cuatro pruebas nuevas cubren decisión y reintento, alertas no aditivas, permisos y aislamiento, y estados terminales. Django no detectó cambios de modelos pendientes. Las [evidencias visuales I1](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49118489019) corresponden a la regresión existente. [SonarCloud](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/151094291994) aprobó el Quality Gate con cero incidencias nuevas.


## Aceptación técnica independiente

Revisión favorable sobre el commit 8a29d7f7839e0e5047f9015ff4f561bb75099d36. Se acepta el alcance de T23, sus pruebas, permisos, aislamiento y control de alertas. Se autoriza la integración de la PR #43. T23 e HU-I3-03 quedan pendientes de actualización administrativa tras la validación posintegración.
