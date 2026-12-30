[English](README.md) · [Português](README.pt-BR.md) · **Español**

# Guía de despliegue y reversión

[README del repositorio](../README.es.md) · [PR #1](https://github.com/guimotta11/Full-HTML-Showcase/pull/1)

Ejecuta los comandos desde la raíz del repositorio con Python 3.10+, boto3 y AWS CLI v2. Selecciona una cuenta dedicada al laboratorio y comprueba la identidad. Usa el mismo perfil y la misma región en todos los comandos. Se necesitan permisos para crear recursos de CloudFormation, S3 y CloudFront, consultar, publicar, invalidar la caché y eliminar los recursos.

```sh
python -m pip install boto3
aws sts get-caller-identity
```

El bucket de S3 bloquea el acceso público, cifra los datos en el servidor y conserva las versiones de los objetos. CloudFront firma las solicitudes con Origin Access Control (OAC). La política del bucket permite la lectura a esta distribución. Una función de solicitud del visitante reescribe cuatro rutas, con o sin barra final. CloudFront redirige HTTP a HTTPS y aplica cabeceras de seguridad. Los archivos ausentes devuelven una página personalizada con HTTP 404, incluso cuando el origen privado responde con 403.

## Desplegar y publicar

```sh
aws cloudformation validate-template --template-body file://aws-lab/template.yaml --region us-east-2
aws cloudformation deploy --template-file aws-lab/template.yaml --stack-name full-html-showcase --region us-east-2
```

El script publica las cinco páginas, la página de error y dos vistas previas en PNG. Después invalida la caché de la distribución. Espera a que CloudFront termine el despliegue. Al activar el versionado por primera vez, deja hasta 15 minutos para que S3 propague el cambio antes de escribir objetos.

```sh
python aws-lab/showcase.py publish --stack-name full-html-showcase --region us-east-2
```

## Probar el sitio y restaurar la página de inicio

Ejecuta la prueba en un despliegue dedicado. El script comprueba el origen privado, las cabeceras de seguridad, los aciertos de caché, el contenido de las páginas y las imágenes. Publica un cambio temporal en `index.html`, invalida `/` y `/index.html` y comprueba el contenido nuevo. Después copia la versión original de S3 para convertirla en la versión actual, vuelve a invalidar ambas rutas y compara la página restaurada byte a byte. El informe JSON omite los identificadores de la cuenta y de los recursos.

```sh
python aws-lab/showcase.py test --stack-name full-html-showcase --region us-east-2
```

## Resultados de las pruebas en AWS

El 30/12/2026 (UTC), desplegué la pila en `us-east-2` y publiqué ocho archivos. El acceso anónimo a S3 devolvió **HTTP 403**. CloudFront redirigió HTTP a HTTPS con **301** y sirvió las cinco páginas y las dos vistas previas en PNG con **HTTP 200**. Comprobé las cuatro rutas cortas con y sin barra final, las cinco cabeceras de seguridad y la página personalizada de error HTTP 404. Las tres solicitudes repetidas a `/movies` se atendieron desde la caché.

Publiqué un cambio temporal en la página de inicio y lo verifiqué tras invalidar `/` y `/index.html`. Después copié la versión anterior de S3, volví a invalidar ambas rutas y confirmé que las dos URL devolvieron los mismos bytes de la página original. En el navegador, probé los cuatro enlaces, el regreso a la página de inicio y la carga de las dos imágenes.

[Evidencias](evidence/showcase.json) · [PR #1](https://github.com/guimotta11/Full-HTML-Showcase/pull/1)

## Eliminar recursos

El comando de limpieza elimina de forma permanente todas las versiones y los marcadores de eliminación del bucket del laboratorio. Usa solo la pila dedicada a las pruebas. Espera a que se elimine la distribución antes de comprobar el estado final en CloudFormation.

```sh
python aws-lab/showcase.py empty --stack-name full-html-showcase --region us-east-2
aws cloudformation delete-stack --stack-name full-html-showcase --region us-east-2
aws cloudformation wait stack-delete-complete --stack-name full-html-showcase --region us-east-2
```
