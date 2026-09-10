'use client';

import { useState } from 'react';
import { createRoot } from 'react-dom/client';
import { useNoteStore } from '../store/useNoteStore';

export default function NoteForm() {
  const [title, setTitle] = useState('');
  const setNotes = useNoteStore((s) => s.setNotes);

  async function submit() {
    const res = await fetch('/api/notes', {
      method: 'POST',
      body: JSON.stringify({ title, body: '' }),
    });
    if (res.ok) setNotes([]);
  }

  return (
    <form onSubmit={(e) => { e.preventDefault(); submit(); }}>
      <input value={title} onChange={(e) => setTitle(e.target.value)} />
      <button type="submit">save</button>
    </form>
  );
}

export { createRoot };
