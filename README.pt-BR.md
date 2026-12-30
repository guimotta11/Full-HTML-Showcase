[English](README.md) · **Português** · [Español](README.es.md)

# Full HTML Showcase na AWS

Adaptei dois exercícios de HTML, um ranking de filmes e um convite de aniversário, para um site estático com origem privada no S3. O CloudFront entrega o site por HTTPS. Uma CloudFront Function mapeia URLs curtas para os arquivos HTML. Usei o versionamento do S3 para testar uma atualização e restaurar a versão anterior da página inicial.

[Guia de implantação e rollback](aws-lab/README.pt-BR.md) · [PR #1](https://github.com/guimotta11/Full-HTML-Showcase/pull/1)

## Resultados dos testes na AWS

O template do CloudFormation passou na validação. A implantação e o teste de rollback na AWS estão em andamento.
