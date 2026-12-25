import test from 'node:test'
import assert from 'node:assert/strict'
import { createDevelopment, supplierInput, supplierUrl, supplierLimit } from '../public/development.js'

test('登记供应商时清除首尾空白，至少填写一项，允许只有联系方式', () => {
  assert.equal(supplierLimit, 3)
  const fields = new Map([['name', '  '], ['contact', ' \n询价专员\nsample@example.org ']])
  assert.deepEqual(supplierInput(fields), { name: '', url: '', contact: '询价专员\nsample@example.org' })
  assert.throws(() => supplierInput(new Map()), /至少/)
  fields.set('url', 'ftp://example.org/item')
  assert.throws(() => supplierInput(fields), /完整/)
})

test('供应商链接可携带商品参数，但不接受无效地址、脚本和账号密码', () => {
  for (const unsafe of ['javascript:alert(1)', 'data:text/html,test', 'ftp://example.org',
    '//example.org', 'https:///x', 'http://', 'https://user:pw@host/', 'http://@host',
    'https://invalid port/', 'https://example.org:200000/', 'https://example.org/\\abc']) {
    assert.equal(supplierUrl(unsafe), '', unsafe)
  }
  const valid = 'https://example.org/item?id=42&shop=shanghai#detail'
  assert.equal(supplierUrl(valid), valid)
  assert.equal(supplierUrl('http://example.org?contact=me@example.org'), 'http://example.org/?contact=me@example.org')
})

test('开发清单区分未加入、待补与已有供应商，按产品或供应商资料检索', () => {
  const products = ['A','B','C'].map(asin => ({ asin, _search: 'item ' + asin.toLowerCase() }))
  const data = { products, development: { A: [], B: [{ name:'工厂甲', url:'https://example.org/42', contact:'Test@example.org' }] } }
  const dev = createDevelopment({ data, clean: value => value.trim().toLowerCase() })
  const found = (query = '', status = '') => products.filter(r => dev.matches(r, { query, status })).map(r => r.asin)
  assert.equal(dev.count(), 2)
  assert.deepEqual(found(), ['A','B'])
  assert.deepEqual(found('', 'missing'), ['A'])
  assert.deepEqual(found('', 'linked'), ['B'])
  assert.deepEqual(found('ITEM A'), ['A'])
  assert.deepEqual(found('工厂甲'), ['B'])
  assert.deepEqual(found('test@'), ['B'])
  assert.deepEqual(found('/42'), ['B'])
  delete data.development.B
  assert.deepEqual(found(), ['A'])
  delete data.development
  assert.deepEqual(found(), [])
})
