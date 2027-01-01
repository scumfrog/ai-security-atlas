import type { APIRoute } from 'astro';
import { getAtlas } from '@/lib/atlas';
import { toItem } from '@/lib/items';

export const GET: APIRoute = async () => {
  const { resources } = await getAtlas();
  return new Response(JSON.stringify(resources.map(toItem)), {
    headers: { 'Content-Type': 'application/json' },
  });
};
