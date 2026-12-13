const assert = require('node:assert/strict');
const parser = require('@apidevtools/swagger-parser');

function example(schema) {
  if (schema.example !== undefined) return schema.example;
  if (schema.type === 'object')
    return Object.fromEntries(
      Object.entries(schema.properties).map(([key, value]) => [
        key,
        example(value),
      ]),
    );
  throw new Error('Missing example for ' + schema.type);
}

async function checkMock() {
  const api = await parser.validate('docs/api/openapi.yaml');
  const base = 'http://127.0.0.1:4010';
  assert(api.servers.some((server) => server.url === base));
  let count = 0;
  for (const [path, methods] of Object.entries(api.paths)) {
    for (const [method, op] of Object.entries(methods)) {
      const headers = {};
      if (op.security?.some((scheme) => scheme.eventSignature))
        headers['X-Event-Signature'] = 'mock-signature';
      else if ((op.security ?? api.security).length)
        headers.Authorization = 'Bearer mock-token';
      let route = path;
      const query = new URLSearchParams();
      for (const p of op.parameters ?? []) {
        const value = p.schema.default ?? example(p.schema);
        if (p.in === 'header') headers[p.name] = String(value);
        if (p.in === 'path') route = route.replace('{' + p.name + '}', value);
        if (p.in === 'query') query.set(p.name, value);
      }
      const url = new URL(route, base);
      url.search = query.toString();
      let body;
      if (op.requestBody) {
        const [[mime, media]] = Object.entries(op.requestBody.content);
        const data = example(media.schema);
        headers['Content-Type'] = mime;
        body =
          mime === 'application/json'
            ? JSON.stringify(data)
            : new URLSearchParams(data);
      }
      const response = await fetch(url, {
        method: method.toUpperCase(),
        headers,
        body,
        redirect: 'error',
        signal: AbortSignal.timeout(5000),
      });
      const text = await response.text();
      const expected = Object.keys(op.responses).find((code) =>
        code.startsWith('2'),
      );
      assert.equal(
        String(response.status),
        expected,
        op.operationId + ' ' + response.status + ' ' + text,
      );
      if (expected === '204') assert.equal(text, '');
      else {
        const schema =
          op.responses[expected].content['application/json'].schema;
        const data = JSON.parse(text);
        if (schema.type === 'array') assert(Array.isArray(data));
        for (const row of schema.type === 'array' ? data : [data]) {
          for (const key of (schema.items ?? schema).required)
            assert(Object.hasOwn(row, key), op.operationId + ' missing ' + key);
        }
      }
      console.log(response.status, method.toUpperCase(), path);
      count++;
    }
  }
  console.log(count, 'Prism operations checked');
}
checkMock().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
