import Link from 'next/link';
import dayjs from 'dayjs';
import { useNoteStore } from '../store/useNoteStore';
import { supabase } from '../lib/supabase';

export default async function Page() {
  const { data } = await supabase.from('notes').select('*');
  const today = dayjs().format('YYYY-MM-DD');
  return (
    <main>
      <p>{today}</p>
      <p>{(data ?? []).length} notes</p>
      <Link href="/new">new</Link>
    </main>
  );
}

export { useNoteStore };
