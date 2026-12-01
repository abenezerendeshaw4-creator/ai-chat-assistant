import type { ToolActivity } from '../types'

export function ToolCallCard({ tool }: { tool: ToolActivity }) {
  const args = tool.args ? Object.values(tool.args).map(String).join(', ') : ''
  return (
    <details className={`tool ${tool.status}`}>
      <summary>
        <span className="tool-status">{tool.status === 'running' ? '⏳' : '✓'}</span>
        <code>
          {tool.name}({args})
        </code>
      </summary>
      {tool.result && <pre>{tool.result}</pre>}
    </details>
  )
}
