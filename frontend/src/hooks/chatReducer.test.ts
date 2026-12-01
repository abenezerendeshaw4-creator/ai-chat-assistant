import { describe, expect, it } from 'vitest'
import type { StreamEvent } from '../lib/chatStream'
import { chatReducer, initialChatState, toolsFromServer, type ChatState } from './chatReducer'

const run = (events: StreamEvent[], start: ChatState = initialChatState) =>
  events.reduce(
    (s, event) => chatReducer(s, { type: 'stream', event }),
    chatReducer(start, { type: 'sent', text: 'What is 2+2?', tempId: 't1' }),
  )

describe('chatReducer', () => {
  it('adds the user message and a pending assistant placeholder on send', () => {
    const state = chatReducer(initialChatState, { type: 'sent', text: 'hello', tempId: 't1' })
    expect(state.streaming).toBe(true)
    expect(state.messages.map((m) => [m.role, m.content, m.pending ?? false])).toEqual([
      ['user', 'hello', false],
      ['assistant', '', true],
    ])
  })

  it('appends streamed tokens to the assistant message', () => {
    const state = run([
      { type: 'token', text: 'It is ' },
      { type: 'token', text: '4.' },
    ])
    expect(state.messages.at(-1)?.content).toBe('It is 4.')
  })

  it('tracks a tool call from running to done', () => {
    const running = run([{ type: 'tool_call', id: 'c1', name: 'calculator', args: { expression: '2+2' } }])
    expect(running.messages.at(-1)?.tools).toEqual([
      { id: 'c1', name: 'calculator', args: { expression: '2+2' }, status: 'running' },
    ])

    const done = chatReducer(running, {
      type: 'stream',
      event: { type: 'tool_result', id: 'c1', name: 'calculator', content: '4' },
    })
    expect(done.messages.at(-1)?.tools[0]).toMatchObject({ status: 'done', result: '4' })
  })

  it('finalises the message with the server id on done', () => {
    const state = run([
      { type: 'token', text: '4' },
      { type: 'done', message_id: 'srv-1' },
    ])
    expect(state.streaming).toBe(false)
    expect(state.messages.at(-1)).toMatchObject({ id: 'srv-1', pending: false })
  })

  it('stops streaming and records the error', () => {
    const state = run([{ type: 'error', message: 'boom' }])
    expect(state).toMatchObject({ streaming: false, error: 'boom' })
  })
})

describe('toolsFromServer', () => {
  it('merges call and result events by id', () => {
    expect(
      toolsFromServer([
        { type: 'call', id: 'c1', name: 'web_search', args: { query: 'x' } },
        { type: 'result', id: 'c1', name: 'web_search' },
      ]),
    ).toEqual([{ id: 'c1', name: 'web_search', args: { query: 'x' }, status: 'done' }])
  })
})
