// Tests for the duplicate cookie model. Author: Sandeep Belgavi. Run: node --test cookies.check.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { Jar, firstWins, lastWins, model, readUnique } from './cookies.mjs';

test('a longer path is sent first, whatever was stored first', () => {
  assert.deepEqual(model('two paths').headers, ['lang=en', 'lang=kn; lang=en']);
  assert.deepEqual(model('parent domain with a longer path').headers, ['sid=own', 'sid=planted; sid=own']);
});

test('with equal paths the older cookie is sent first', () => {
  assert.equal(model('host first, then parent domain').headers[0], 'sid=own; sid=planted');
  assert.equal(model('parent domain first, then host').headers[0], 'sid=planted; sid=own');
});

test('neither reading rule protects the host cookie', () => {
  const [, longer] = model('parent domain with a longer path').headers;
  assert.equal(firstWins(longer, 'sid'), 'planted');
  assert.equal(lastWins(model('host first, then parent domain').headers[0], 'sid'), 'planted');
});

test('a delete must repeat the Domain attribute', () => {
  assert.deepEqual(model('delete without the Domain attribute'), { results: ['stored', 'nothing deleted'], headers: ['lang=en', 'lang=en'] });
  const jar = new Jar();
  jar.set('help.books.localhost', '/', 'lang=en; Path=/; Domain=books.localhost');
  assert.equal(jar.set('help.books.localhost', '/', 'lang=; Path=/; Domain=books.localhost; Max-Age=0'), 'deleted');
});

test('the __Host- prefix keeps the sibling out', () => {
  assert.deepEqual(model('__Host- name'), { results: ['stored', 'rejected'], headers: ['__Host-sid=own', '__Host-sid=own'] });
});

test('readUnique refuses an ambiguous header', () => {
  assert.throws(() => readUnique('sid=a; sid=b', 'sid'), /sent 2 times/);
  assert.equal(readUnique('sid=a; lang=en', 'sid'), 'a');
  assert.equal(readUnique('lang=en', 'sid'), undefined);
});

test('replacing keeps the place in the order', () => {
  const jar = new Jar(), h = 'help.books.localhost';
  jar.set(h, '/', 'sid=own; Path=/');
  jar.set(h, '/', 'sid=parent; Path=/; Domain=books.localhost');
  assert.equal(jar.set(h, '/', 'sid=new; Path=/'), 'replaced');
  assert.equal(jar.header(h, '/'), 'sid=new; sid=parent');
});

test('path matching stops at a path segment', () => {
  const jar = new Jar(), h = 'help.books.localhost';
  jar.set(h, '/', 'lang=kn; Path=/account');
  assert.deepEqual(['/account', '/account/x', '/accounts'].map(p => jar.header(h, p)), ['lang=kn', 'lang=kn', '']);
});
