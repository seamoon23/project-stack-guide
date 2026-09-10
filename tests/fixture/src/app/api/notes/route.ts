import { z } from 'zod';
import { createClient } from '@supabase/supabase-js';

const bodySchema = z.object({ title: z.string().min(1), body: z.string() });

// 서버 전용 클라이언트 — 서비스 롤 키 사용
const admin = createClient(
  process.env.NEXT_PUBLIC_SUPABASE_URL as string,
  process.env.SUPABASE_SERVICE_ROLE_KEY as string
);

export async function POST(req: Request) {
  const parsed = bodySchema.safeParse(await req.json());
  if (!parsed.success) return new Response('invalid', { status: 400 });
  const { error } = await admin.from('notes').insert(parsed.data);
  return new Response(error ? 'fail' : 'ok', { status: error ? 500 : 201 });
}
