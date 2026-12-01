import { describe, expect, it } from 'vitest'
import { SSEParser } from './sse'

describe('SSEParser', () => {
  it('parses complete events', () => {
    const parser = new SSEParser()
    const out = parser.push('event: token\ndata: {"text":"Hi"}\n\nevent: done\ndata: {}\n\n')
    expect(out).toEqual([
      { event: 'token', data: '{"text":"Hi"}' },
      { event: 'done', data: '{}' },
    ])
  })

  it('buffers events split across chunks', () => {
    const parser = new SSEParser()
    expect(parser.push('event: tok')).toEqual([])
    expect(parser.push('en\ndata: {"te')).toEqual([])
    expect(parser.push('xt":"a"}\n')).toEqual([])
    expect(parser.push('\n')).toEqual([{ event: 'token', data: '{"text":"a"}' }])
  })

  it('handles CRLF line endings, comments and multi-line data', () => {
    const parser = new SSEParser()
    const out = parser.push(': keep-alive\r\n\r\ndata: line1\r\ndata: line2\r\n\r\n')
    expect(out).toEqual([{ event: 'message', data: 'line1\nline2' }])
  })
})
