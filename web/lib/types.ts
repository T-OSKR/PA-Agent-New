/** TypeScript mirror of Python schemas.py — keep in sync when adding fields. */

export const CATEGORIES = ["ai", "hacking", "astrology", "other"] as const;
export type Category = (typeof CATEGORIES)[number];

export const PRIORITY_LEVELS = ["READ", "SKIM", "SKIP", "HOLD", "EXPIRED"] as const;
export type Priority = (typeof PRIORITY_LEVELS)[number];

export const ENGAGEMENT_STATES = ["none", "done", "re-read", "pinned", "skip", "later"] as const;
export type Engagement = (typeof ENGAGEMENT_STATES)[number];

export const TIERS = ["hot", "warm", "cold"] as const;
export type Tier = (typeof TIERS)[number];

export const CONTENT_TYPES = [
  "article", "video", "video_no_transcript", "paywalled", "fetch_failed", "unknown",
] as const;
export type ContentType = (typeof CONTENT_TYPES)[number];

export const SOURCES = ["discord", "telegram", "reddit", "youtube", "web", "bookmarklet", "manual", "pocket", "raindrop"] as const;
export type Source = (typeof SOURCES)[number];

/** Raw link waiting to be processed — queue/unprocessed.json */
export interface LinkObject {
  id: string;
  url: string;
  source: Source;
  note: string | null;
  saved_at: string;
  processed: boolean;
}

/** Processed item — index/{category}.json */
export interface IndexItem {
  id: string;
  url: string;
  source: Source;
  saved_at: string;
  title: string;
  gist: string;
  primary_category: Category;
  secondary_categories: Category[];
  confidence: Record<Category, number>;
  priority: Priority;
  priority_reason: string;
  redundancy_score: number;
  content_type: ContentType;
  note: string | null;
  processed_at: string | null;
  discord_message_id: string | null;
  discord_channel_id: string | null;
  engagement: Engagement;
  engagement_updated_at: string | null;
  age_reset_at: string | null;
  tier: Tier;
  is_partial: boolean;
  // v2 — user-editable
  user_note: string | null;
  highlights: string[];
}

/** Reporter decision log entry */
export interface DecisionLogEntry {
  timestamp: string;
  item_id: string | null;
  action: string;
  reason: string;
  confidence: number;
  triggered_by: string;
}

/** Stats response from /api/stats */
export interface StatsData {
  total: number;
  total_hot: number;
  total_warm: number;
  total_cold: number;
  by_category: Record<Category, number>;
  by_engagement: Record<Engagement, number>;
  by_source: Record<string, number>;
  by_priority: Record<Priority, number>;
  read_rate: number;
  saved_last_30d: number;
  saved_by_day: { date: string; count: number }[];
}

/** Paginated items response from /api/items */
export interface ItemsResponse {
  items: IndexItem[];
  total: number;
  page: number;
  per_page: number;
}

/** Intake request body */
export interface IntakeRequest {
  url: string;
  source?: string;
  note?: string;
}
