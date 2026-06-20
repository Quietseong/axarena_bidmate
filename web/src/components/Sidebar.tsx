import { MaterialIcons } from "@expo/vector-icons";

import { View, Text, TextInput, Pressable, ScrollView } from "@/tw";
import { C } from "@/theme/tokens";

type Item = { icon: keyof typeof MaterialIcons.glyphMap; label: string; active?: boolean };

const RECENT: Item[] = [
  { icon: "description", label: "2026 경북 글로벌 미래모빌리티 포럼", active: true },
  { icon: "history", label: "○○ 청년창업 지원센터 운영 위탁" },
  { icon: "history", label: "1인 창조기업 판로개척 프로그램" },
  { icon: "history", label: "초기창업패키지 멘토링 운영" },
  { icon: "history", label: "G-콘텐츠 테스트베드 지원사업" },
];

const LAST_WEEK: Item[] = [
  { icon: "history", label: "지역축제 운영대행 용역" },
  { icon: "history", label: "수출상담회 기획·운영" },
];

function HistoryRow({ item }: { item: Item }) {
  if (item.active) {
    return (
      <Pressable className="flex-row items-center gap-3 border-l-4 border-primary bg-surface-container-highest px-4 py-3">
        <MaterialIcons name={item.icon} size={20} color={C.primary} />
        <Text numberOfLines={1} className="flex-1 font-sans text-sm text-primary">
          {item.label}
        </Text>
      </Pressable>
    );
  }
  return (
    <Pressable className="flex-row items-center gap-3 px-4 py-3 hover:bg-surface-variant">
      <MaterialIcons name={item.icon} size={20} color={C.onSurfaceVariant} />
      <Text numberOfLines={1} className="flex-1 font-sans text-sm text-on-surface-variant">
        {item.label}
      </Text>
    </Pressable>
  );
}

export function Sidebar() {
  return (
    <View className="h-full w-[280px] flex-col border-r border-outline-variant bg-surface-container">
      {/* Brand */}
      <View className="flex-row items-center gap-3 p-6">
        <View className="h-10 w-10 items-center justify-center rounded-lg bg-primary">
          <MaterialIcons name="gavel" size={22} color={C.onPrimary} />
        </View>
        <View>
          <Text className="font-sans text-xl font-bold text-on-surface">비드메이트</Text>
          <Text className="font-geist text-xs text-on-surface-variant">입찰서류 자동화</Text>
        </View>
      </View>

      {/* Search */}
      <View className="mb-6 px-4">
        <View className="flex-row items-center rounded-full border border-outline-variant bg-surface-container-low">
          <View className="pl-3">
            <MaterialIcons name="search" size={18} color={C.onSurfaceVariant} />
          </View>
          <TextInput
            placeholder="공고·세션 검색"
            placeholderTextColor={C.outline}
            className="flex-1 px-2 py-2 font-sans text-sm text-on-surface"
          />
        </View>
      </View>

      {/* History */}
      <ScrollView className="flex-1" contentContainerClassName="px-2 pb-4">
        <View className="mb-2 flex-row items-center justify-between px-3">
          <Text className="font-geist text-xs uppercase tracking-wider text-outline">이력</Text>
          <MaterialIcons name="more-vert" size={16} color={C.onSurfaceVariant} />
        </View>
        <View className="gap-1">
          {RECENT.map((it) => (
            <HistoryRow key={it.label} item={it} />
          ))}
        </View>
        <View className="mb-2 mt-6 px-3">
          <Text className="font-geist text-xs uppercase tracking-wider text-outline">지난 주</Text>
        </View>
        <View className="gap-1">
          {LAST_WEEK.map((it) => (
            <HistoryRow key={it.label} item={it} />
          ))}
        </View>
      </ScrollView>

      {/* Footer */}
      <View className="gap-4 border-t border-outline-variant p-4">
        {/* Theme toggle (시각용) */}
        <View className="flex-row items-center rounded-full bg-surface-container-low p-1">
          <View className="flex-1 flex-row items-center justify-center gap-2 rounded-full py-2">
            <MaterialIcons name="light-mode" size={16} color={C.onSurfaceVariant} />
            <Text className="font-geist text-xs text-on-surface-variant">라이트</Text>
          </View>
          <View className="flex-1 flex-row items-center justify-center gap-2 rounded-full bg-surface-container-highest py-2">
            <MaterialIcons name="dark-mode" size={16} color={C.primary} />
            <Text className="font-geist text-xs text-primary">다크</Text>
          </View>
        </View>

        {/* Profile */}
        <View className="flex-row items-center gap-3 px-2">
          <View className="h-10 w-10 items-center justify-center rounded-full border border-outline-variant bg-surface-container-highest">
            <Text className="font-sans text-sm font-bold text-on-surface">담</Text>
          </View>
          <View className="flex-1">
            <Text numberOfLines={1} className="font-geist text-xs font-bold text-on-surface">담당자</Text>
            <Text numberOfLines={1} className="font-geist text-xs text-on-surface-variant">manager@intwin.co.kr</Text>
          </View>
          <MaterialIcons name="settings" size={20} color={C.onSurfaceVariant} />
        </View>
      </View>
    </View>
  );
}
