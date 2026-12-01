export interface SSEMessage {
  event: string
  data: string
}

/**
 * Incremental Server-Sent Events parser. Network chunks can split an event anywhere,
 * so partial input is buffered until a blank line completes the event.
 */
export class SSEParser {
  private buffer = ''

  push(chunk: string): SSEMessage[] {
    this.buffer += chunk.replace(/\r\n/g, '\n')
    const messages: SSEMessage[] = []

    let boundary = this.buffer.indexOf('\n\n')
    while (boundary !== -1) {
      const block = this.buffer.slice(0, boundary)
      this.buffer = this.buffer.slice(boundary + 2)
      const message = parseBlock(block)
      if (message) messages.push(message)
      boundary = this.buffer.indexOf('\n\n')
    }
    return messages
  }
}

function parseBlock(block: string): SSEMessage | null {
  let event = 'message'
  const data: string[] = []
  for (const line of block.split('\n')) {
    if (line.startsWith(':')) continue // comment / keep-alive
    const colon = line.indexOf(':')
    const field = colon === -1 ? line : line.slice(0, colon)
    const value = colon === -1 ? '' : line.slice(colon + 1).replace(/^ /, '')
    if (field === 'event') event = value
    else if (field === 'data') data.push(value)
  }
  return data.length ? { event, data: data.join('\n') } : null
}
