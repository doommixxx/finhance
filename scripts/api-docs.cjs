const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const swagger = require('swagger-ui-dist').getAbsoluteFSPath();
const files = new Map([
  ['/openapi.yaml', ['docs/api/openapi.yaml', 'application/yaml']],
  ['/swagger-ui.css', [path.join(swagger, 'swagger-ui.css'), 'text/css']],
  [
    '/swagger-ui-bundle.js',
    [path.join(swagger, 'swagger-ui-bundle.js'), 'application/javascript'],
  ],
]);
http
  .createServer((req, res) => {
    if (req.url === '/') {
      res.setHeader('Content-Type', 'text/html; charset=utf-8');
      return res.end(`<!doctype html><html lang="ru"><title>Finhance API</title>
<link rel="icon" href="data:,"><link rel="stylesheet" href="/swagger-ui.css"><div id="api"></div>
<script src="/swagger-ui-bundle.js"></script>
<script>SwaggerUIBundle({url:'/openapi.yaml',dom_id:'#api',validatorUrl:null})</script></html>`);
    }
    if (!files.has(req.url)) return res.writeHead(404).end();
    const [file, mime] = files.get(req.url);
    res.setHeader('Content-Type', mime);
    fs.createReadStream(file)
      .on('error', () => res.writeHead(500).end())
      .pipe(res);
  })
  .listen(8080, '127.0.0.1', () =>
    console.log('Swagger UI http://127.0.0.1:8080/'),
  );
