import { MaterialIcons } from "@expo/vector-icons";

import { View, Text, Pressable } from "@/tw";
import { C } from "@/theme/tokens";

const TABS = ["분석", "서식", "이력"] as const;

type Props = { onDownload: () => void; downloadEnabled: boolean };

export function TopAppBar({ onDownload, downloadEnabled }: Props) {
  return (
    <View className="h-[72px] flex-row items-center justify-between border-b border-outline-variant bg-surface px-8">
      {/* Left: title + tabs */}
      <View className="flex-row items-center gap-6">
        <Text className="font-sans text-xl font-semibold text-on-surface">입찰 워크스페이스</Text>
        <View className="flex-row items-center gap-6">
          {TABS.map((tab, i) => (
            <Pressable key={tab} className={i === 0 ? "border-b-2 border-primary pb-1" : "pb-1"}>
              <Text
                className={
                  i === 0
                    ? "font-geist text-xs font-bold text-primary"
                    : "font-geist text-xs text-on-surface-variant hover:text-on-surface"
                }
              >
                {tab}
              </Text>
            </Pressable>
          ))}
        </View>
      </View>

      {/* Right: actions */}
      <View className="flex-row items-center gap-4">
        <View className="flex-row items-center gap-2">
          <Pressable className="rounded-full p-2 hover:bg-surface-variant">
            <MaterialIcons name="notifications" size={20} color={C.onSurfaceVariant} />
          </Pressable>
          <Pressable className="rounded-full p-2 hover:bg-surface-variant">
            <MaterialIcons name="help-outline" size={20} color={C.onSurfaceVariant} />
          </Pressable>
        </View>
        <Pressable
          onPress={onDownload}
          disabled={!downloadEnabled}
          className="flex-row items-center gap-2 rounded-full bg-primary px-5 py-2"
          style={downloadEnabled ? undefined : { opacity: 0.4 }}
        >
          <MaterialIcons name="download" size={18} color={C.onPrimary} />
          <Text className="font-geist text-xs font-bold text-on-primary">HWPX 다운로드</Text>
        </Pressable>
      </View>
    </View>
  );
}
