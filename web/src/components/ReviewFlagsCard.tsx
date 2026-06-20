import { MaterialIcons } from "@expo/vector-icons";

import { View, Text, Pressable } from "@/tw";
import { C } from "@/theme/tokens";
import type { Draft } from "@/data/mockDraft";

export function ReviewFlagsCard({ draft }: { draft: Draft }) {
  const caution = draft.flags.filter((f) => f.level === "caution").length;
  const confirm = draft.flags.filter((f) => f.level === "confirm").length;
  // 정상 슬롯(검토 불필요로 채워진 항목 수) — 디자인용 더미값
  const okSlots = 12;

  return (
    <View className="gap-4 rounded-xl border border-outline-variant bg-surface-container-low p-6">
      <Text className="font-sans text-xl font-semibold text-on-surface">검토 플래그</Text>

      <View className="gap-3">
        <View className="flex-row items-center justify-between rounded-lg border border-red-500/20 bg-red-500/10 p-3">
          <View className="flex-row items-center gap-3">
            <MaterialIcons name="priority-high" size={18} color={C.error} />
            <Text className="font-geist text-xs text-on-surface">[해석 주의]</Text>
          </View>
          <Text className="font-sans text-base font-bold text-error">{caution}</Text>
        </View>

        <View className="flex-row items-center justify-between rounded-lg border border-yellow-500/20 bg-yellow-500/10 p-3">
          <View className="flex-row items-center gap-3">
            <MaterialIcons name="report-problem" size={18} color={C.tertiary} />
            <Text className="font-geist text-xs text-on-surface">[확인 필요]</Text>
          </View>
          <Text className="font-sans text-base font-bold text-tertiary">{confirm}</Text>
        </View>

        <View className="flex-row items-center justify-between rounded-lg border border-green-500/20 bg-green-500/10 p-3">
          <View className="flex-row items-center gap-3">
            <MaterialIcons name="check-circle" size={18} color={C.green400} />
            <Text className="font-geist text-xs text-on-surface">정상 슬롯</Text>
          </View>
          <Text className="font-sans text-base font-bold text-green-400">{okSlots}</Text>
        </View>
      </View>

      <Pressable className="items-center rounded-lg border border-outline-variant bg-surface-container-highest py-2 hover:bg-surface-variant">
        <Text className="font-geist text-xs text-on-surface">전체 플래그 보기</Text>
      </Pressable>
    </View>
  );
}
