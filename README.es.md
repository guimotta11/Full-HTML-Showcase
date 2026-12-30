[English](README.md) · [Português](README.pt-BR.md) · **Español**

# Full HTML Showcase en AWS

[![Validación del laboratorio de S3 y CloudFront](https://github.com/guimotta11/Full-HTML-Showcase/actions/workflows/showcase-lab.yml/badge.svg?event=pull_request)](https://github.com/guimotta11/Full-HTML-Showcase/actions/workflows/showcase-lab.yml)

Adapté dos ejercicios de HTML, una lista de películas y una invitación de cumpleaños, para crear un sitio estático con un origen privado en S3. CloudFront sirve el sitio por HTTPS. Una función de CloudFront asigna las URL cortas a los archivos HTML. Usé el versionado de S3 para probar una actualización y restaurar la versión anterior de la página de inicio.

[Guía de despliegue y reversión](aws-lab/README.es.md) · [PR #1](https://github.com/guimotta11/Full-HTML-Showcase/pull/1)

## Resultados de las pruebas en AWS

El 30/12/2026 (UTC), desplegué la pila en `us-east-2` y publiqué ocho archivos. El acceso anónimo a S3 devolvió **HTTP 403**. CloudFront redirigió HTTP a HTTPS con **301** y sirvió las cinco páginas y las dos vistas previas en PNG con **HTTP 200**. Comprobé las cuatro rutas cortas con y sin barra final, las cinco cabeceras de seguridad y la página personalizada de error HTTP 404. Las tres solicitudes repetidas a `/movies` se atendieron desde la caché.

Publiqué un cambio temporal en la página de inicio y lo verifiqué tras invalidar `/` y `/index.html`. Después copié la versión anterior de S3, volví a invalidar ambas rutas y confirmé que las dos URL devolvieron los mismos bytes de la página original. En el navegador, probé los cuatro enlaces, el regreso a la página de inicio y la carga de las dos imágenes.

[Evidencias](aws-lab/evidence/showcase.json)
