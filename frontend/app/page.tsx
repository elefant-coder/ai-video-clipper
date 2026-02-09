import { UrlInput } from "@/components/url-input";

export default function HomePage() {
  return (
    <div className="space-y-8">
      <div className="text-center space-y-4">
        <h1 className="text-3xl font-bold tracking-tight">
          長尺動画から
          <span className="text-primary">「面白い」</span>
          切り抜きを自動生成
        </h1>
        <p className="text-muted-foreground max-w-xl mx-auto">
          YouTube URLを入力するだけ。AIが面白いポイントを検出して、
          縦型ショート動画を自動で作成します。
        </p>
      </div>

      <div className="max-w-xl mx-auto">
        <UrlInput />
      </div>

      <div className="grid gap-6 sm:grid-cols-3 pt-8">
        <FeatureCard
          icon="🎯"
          title="AIがハイライトを検出"
          description="名言、笑い、驚きなど「バズりやすい」ポイントを自動で見つけます"
        />
        <FeatureCard
          icon="✂️"
          title="ワンクリックで切り抜き"
          description="面倒な編集作業は不要。AIが最適な長さで動画を切り出します"
        />
        <FeatureCard
          icon="📱"
          title="縦型動画に自動変換"
          description="TikTok、YouTubeショート向けに9:16サイズで出力"
        />
      </div>
    </div>
  );
}

function FeatureCard({
  icon,
  title,
  description,
}: {
  icon: string;
  title: string;
  description: string;
}) {
  return (
    <div className="rounded-xl border border-border bg-card p-5 text-center space-y-2">
      <div className="text-3xl">{icon}</div>
      <h3 className="font-semibold">{title}</h3>
      <p className="text-sm text-muted-foreground">{description}</p>
    </div>
  );
}
