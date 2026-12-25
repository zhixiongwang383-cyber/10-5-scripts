/**
 * 零依赖 ESM 打包器：将 worker/src/*.js 拓扑打包为单文件 build/_worker.js，
 * 每个模块封装在独立闭包中避免命名冲突，并自动验证产物语法。
 */

import fs from 'node:fs'
import path from 'node:path'
import vm from 'node:vm'
import { fileURLToPath } from 'node:url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const ROOT = path.resolve(__dirname, '..')
const SRC = path.join(ROOT, 'worker', 'src')
const BUILD = path.join(ROOT, 'build')

const ORDER = ['radar', 'offers', 'sorftime', 'selection', 'jp', 'us', 'auth', 'index']

function transformModule(name, code) {
  const exportsList = []
  let out = code.replace(
    /^import\s+\{([^}]+)\}\s+from\s+['"]\.\/([a-zA-Z0-9_-]+)\.js['"]\s*;?$/gm,
    (_, bindings, dep) => {
      const mapped = bindings
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean)
        .map((s) => s.replace(/\s+as\s+/, ': '))
        .join(', ')
      return `const { ${mapped} } = __mod_${dep};`
    },
  )

  out = out.replace(/^export\s+(async\s+)?function\s+([A-Za-z0-9_$]+)/gm, (_, asyncKw, fnName) => {
    exportsList.push(fnName)
    return `${asyncKw || ''}function ${fnName}`
  })

  out = out.replace(/^export\s+(const|let|var)\s+([A-Za-z0-9_$]+)/gm, (_, decl, varName) => {
    exportsList.push(varName)
    return `${decl} ${varName}`
  })

  if (name === 'index') {
    out = out.replace(/^export\s+default\s+/m, 'const __default_export = ')
    return `const __mod_index = (() => {\n${out}\nreturn __default_export;\n})();`
  }

  return `const __mod_${name} = (() => {\n${out}\nreturn { ${exportsList.join(', ')} };\n})();`
}

const chunks = ['// Bundled Cloudflare Pages _worker.js (auto-generated from worker/src)\n']
for (const name of ORDER) {
  const file = path.join(SRC, `${name}.js`)
  const code = fs.readFileSync(file, 'utf8')
  chunks.push(`// ===== module: ${name}.js =====\n` + transformModule(name, code))
}
chunks.push('\nexport default __mod_index;\n')

const bundled = chunks.join('\n\n')
fs.mkdirSync(BUILD, { recursive: true })
const outFile = path.join(BUILD, '_worker.js')
fs.writeFileSync(outFile, bundled, 'utf8')

// 语法检查（把 export default 去掉后用 vm.Script 解析验证）
new vm.Script(bundled.replace(/\nexport default __mod_index;\s*$/, '\nvoid __mod_index;'), {
  filename: '_worker.js',
})
console.log(`[Bundle] _worker.js written (${(Buffer.byteLength(bundled) / 1024).toFixed(1)} KB), syntax OK.`)
