import { createClient } from '@supabase/supabase-js';

// 브라우저용 클라이언트. 서비스 롤 키는 서버 라우트에서만 쓴다.
export const supabase = createClient(
  process.env.NEXT_PUBLIC_SUPABASE_URL as string,
  process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY as string
);
