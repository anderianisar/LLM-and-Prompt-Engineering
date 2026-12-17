"""Project 3 MVP: chat interface over your RAG + agent (Weeks 10 and 11)."""
import csv
import os
import re
import time
from datetime import datetime

import streamlit as st

from product import answer, execute_action

LOG = 'feedback_log.csv'
st.set_page_config(page_title='Kisan Madadgar', layout='centered')
st.title('Kisan Madadgar')
st.caption('Answers come from official documents. Actions need your OK.')

if 'messages' not in st.session_state:
    st.session_state.messages = []      # [{'role', 'content', 'sources'}]
    st.session_state.pending = None     # an action waiting for confirmation


MASKS = [(r'\b\d{5}-\d{7}-\d\b', '[CNIC]'),
         (r'(?:\+92[- ]?|\b0)3\d{2}[- ]?\d{7}\b', '[PHONE]'),
         (r'\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b', '[EMAIL]')]


def mask(text):
    for pat, tag in MASKS:
        text = re.sub(pat, tag, text)
    return text


def log_event(kind, question='', reply='', extra=''):
    new = not os.path.exists(LOG)
    with open(LOG, 'a', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        if new:
            w.writerow(['time', 'kind', 'question', 'reply', 'extra'])
        w.writerow([datetime.now().isoformat(timespec='seconds'), kind,
                    mask(question), mask(reply[:300]), extra])


# ---- conversation so far ----
for i, m in enumerate(st.session_state.messages):
    with st.chat_message(m['role']):
        st.write(m['content'])
        if m.get('sources'):
            st.caption('Sources: ' + '; '.join(m['sources']))
        if m['role'] == 'assistant' and not m.get('rated'):
            c1, c2, _ = st.columns([1, 1, 8])
            if c1.button('\U0001F44D', key=f'up{i}'):
                m['rated'] = 'up'
                log_event('rating', m.get('question', ''), m['content'], 'up')
            if c2.button('\U0001F44E', key=f'down{i}'):
                m['rated'] = 'down'
                log_event('rating', m.get('question', ''), m['content'], 'down')

# ---- an action waiting for the user's decision ----
if st.session_state.pending:
    act = st.session_state.pending
    st.warning(f"Confirm this action: {act['summary']}")
    c1, c2 = st.columns(2)
    if c1.button('Confirm', type='primary'):
        result = execute_action(act)
        st.session_state.messages.append({'role': 'assistant',
                                          'content': result})
        log_event('action', '', result, act['tool'])
        st.session_state.pending = None
        st.rerun()
    if c2.button('Cancel'):
        st.session_state.messages.append(
            {'role': 'assistant', 'content': 'Cancelled. Nothing was done.'})
        log_event('action_cancelled', '', '', act['tool'])
        st.session_state.pending = None
        st.rerun()

# ---- new question ----
question = st.chat_input('Ask about wheat: sowing, seed, water, rust, spraying...')
if question:
    st.session_state.messages.append({'role': 'user', 'content': question})
    t0 = time.perf_counter()
    try:
        with st.spinner('Checking the documents...'):
            out = answer(question, st.session_state.messages)
    except Exception as e:                       # never show a stack trace
        out = {'answer': 'Sorry, the assistant is unavailable right now. '
                         'Please try again in a minute.',
               'sources': [], 'pending_action': None}
        log_event('error', question, '', type(e).__name__)
    secs = time.perf_counter() - t0
    st.session_state.messages.append({'role': 'assistant',
                                      'content': out['answer'],
                                      'sources': out.get('sources', []),
                                      'question': question})
    st.session_state.pending = out.get('pending_action')
    log_event('answer', question, out['answer'], f'{secs:.2f}s')
    st.rerun()