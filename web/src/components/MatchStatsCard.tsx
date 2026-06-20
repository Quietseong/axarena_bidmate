import { View, Text } from "@/tw";
import type { Draft } from "@/data/mockDraft";

export function MatchStatsCard({ draft }: { draft: Draft }) {
  const { stats } = draft;
  return (
    <View className="overflow-hidden rounded-xl border border-outline-variant bg-surface-container-low">
      <View className="gap-4 p-6">
        <Text className="font-sans text-xl font-semibold text-on-surface">매칭 통계</Text>

        {/* 요건 충족도 게이지 */}
        <View className="gap-1">
          <View className="flex-row justify-between">
            <Text className="font-geist text-xs text-on-surface-variant">요건 충족도</Text>
            <Text className="font-geist text-xs text-primary">{stats.fitScore}%</Text>
          </View>
          <View className="h-1.5 w-full overflow-hidden rounded-full bg-surface-container-highest">
            <View
              className="h-full rounded-full bg-primary"
              style={{ width: `${stats.fitScore}%` }}
            />
          </View>
        </View>

        {/* 2-grid */}
        <View className="flex-row gap-4">
          <View className="flex-1 rounded-lg bg-surface-container-high p-3">
            <Text className="font-geist text-[10px] font-bold uppercase text-outline">참여인력</Text>
            <Text className="font-sans text-xl font-bold text-on-surface">{stats.personnelCount}명</Text>
            <Text className="font-geist text-[10px] text-on-surface-variant">경력충족 {stats.careerGeCount}명</Text>
          </View>
          <View className="flex-1 rounded-lg bg-surface-container-high p-3">
            <Text className="font-geist text-[10px] font-bold uppercase text-outline">수행실적</Text>
            <Text className="font-sans text-xl font-bold text-on-surface">{stats.perfCount}건</Text>
            <Text className="font-geist text-[10px] text-on-surface-variant">유사실적 충족</Text>
          </View>
        </View>
      </View>
    </View>
  );
}
