import { useEffect, useState } from "react";
import {
  App,
  Button,
  Form,
  Input,
  Modal,
  Select,
  Space,
  Tabs,
  Tag,
  Tooltip,
  Typography,
} from "antd";
import {
  CheckCircleFilled,
  CheckOutlined,
  CloseCircleFilled,
  CloudDownloadOutlined,
  CopyOutlined,
  DeleteOutlined,
  EditOutlined,
  PlayCircleOutlined,
  PlusOutlined,
  ReloadOutlined,
  SearchOutlined,
  ThunderboltOutlined,
} from "@ant-design/icons";
import { api } from "../api";
import {
  IMAGE_PROVIDER_CATALOG,
  LLM_PROVIDER_CATALOG,
  PROVIDER_CATEGORIES,
} from "../providerPresets";
import type { ProviderCatalogItem } from "../providerPresets";
import type {
  ModelConfig,
  ProfilePayload,
  ProviderProbePayload,
  ProviderProfile,
  ProviderTestResult,
} from "../types";

type Side = "llm" | "image";

interface KindPreset {
  value: string;
  label: string;
  defaults: { name: string; base_url?: string; model: string };
}

interface ProfileFormValues {
  name: string;
  kind: string;
  base_url?: string;
  model?: string;
  api_key?: string;
}

const LLM_PRESETS: KindPreset[] = [
  {
    value: "deepseek",
    label: "DeepSeek 官方",
    defaults: {
      name: "DeepSeek 官方",
      base_url: "https://api.deepseek.com",
      model: "deepseek-flash",
    },
  },
  {
    value: "ark",
    label: "火山方舟（豆包）",
    defaults: {
      name: "火山方舟（豆包）",
      base_url: "https://ark.cn-beijing.volces.com/api/v3",
      model: "",
    },
  },
  {
    value: "openai_compatible",
    label: "OpenAI 兼容（自定义）",
    defaults: { name: "自定义文本模型", base_url: "", model: "" },
  },
];

const IMAGE_PRESETS: KindPreset[] = [
  {
    value: "ark",
    label: "火山方舟 Seedream",
    defaults: {
      name: "火山方舟 Seedream",
      model: "doubao-seedream-5-0-pro-260628",
    },
  },
  {
    value: "openai_compatible",
    label: "OpenAI 兼容（自定义）",
    defaults: { name: "自定义图像模型", base_url: "", model: "" },
  },
  {
    value: "mock",
    label: "Mock 占位",
    defaults: { name: "Mock 占位", model: "mock" },
  },
];

const LLM_KIND_TAGS: Record<string, string> = {
  deepseek: "DeepSeek",
  ark: "火山方舟",
  openai_compatible: "OpenAI 兼容",
};
const IMAGE_KIND_TAGS: Record<string, string> = {
  ark: "Seedream",
  openai_compatible: "OpenAI 兼容",
  mock: "Mock",
};

function kindTag(side: Side, kind: string): string {
  const map = side === "llm" ? LLM_KIND_TAGS : IMAGE_KIND_TAGS;
  return map[kind] ?? kind;
}

function badgeChar(name: string): string {
  return name.trim().slice(0, 1).toUpperCase() || "?";
}

function errorText(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

function ProviderIcon({
  icon,
  monogram,
  color,
  className,
}: {
  icon?: string;
  monogram: string;
  color?: string;
  className: string;
}) {
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    setFailed(false);
  }, [icon]);
  if (icon && !failed) {
    return (
      <span className={`${className} has-icon`}>
        <img
          src={`/provider-icons/${icon}`}
          alt=""
          aria-hidden
          onError={() => setFailed(true)}
        />
      </span>
    );
  }
  return (
    <span
      className={className}
      style={color ? { color, background: `${color}1a` } : undefined}
      aria-hidden
    >
      {monogram}
    </span>
  );
}

function profileCatalogIcon(
  side: Side,
  profile: ProviderProfile,
): string | undefined {
  const catalog = side === "llm" ? LLM_PROVIDER_CATALOG : IMAGE_PROVIDER_CATALOG;
  const normalize = (url: string) => url.trim().replace(/\/+$/, "").toLowerCase();
  if (profile.base_url) {
    const byBase = catalog.find(
      (item) =>
        item.icon &&
        item.base_url &&
        normalize(item.base_url) === normalize(profile.base_url),
    );
    if (byBase) return byBase.icon;
  }
  const byName = catalog.find(
    (item) => item.icon && item.name === profile.name,
  );
  if (byName) return byName.icon;
  if (profile.kind === "deepseek") return "deepseek.svg";
  if (profile.kind === "ark") return "volcengine.png";
  return undefined;
}

export default function ModelConfigPage() {
  const { message, modal } = App.useApp();
  const [form] = Form.useForm<ProfileFormValues>();
  const [config, setConfig] = useState<ModelConfig | null>(null);
  const [loading, setLoading] = useState(true);
  const [side, setSide] = useState<Side>("llm");
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<ProviderProfile | null>(null);
  const [formKind, setFormKind] = useState("deepseek");
  const [saving, setSaving] = useState(false);
  const [busy, setBusy] = useState("");
  const [pickerOpen, setPickerOpen] = useState(false);
  const [pickerSearch, setPickerSearch] = useState("");
  const [pickerCategory, setPickerCategory] = useState("all");
  const [models, setModels] = useState<string[]>([]);
  const [modelsLoading, setModelsLoading] = useState(false);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState<ProviderTestResult | null>(null);
  const modelValue = Form.useWatch("model", form) as string | undefined;

  const load = async () => {
    setLoading(true);
    try {
      setConfig(await api.getModelConfig());
    } catch (error) {
      message.error(errorText(error));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const presets = side === "llm" ? LLM_PRESETS : IMAGE_PRESETS;
  const profiles =
    side === "llm" ? config?.llm_profiles ?? [] : config?.image_profiles ?? [];
  const activeLlm = config?.llm_profiles.find((profile) => profile.active);
  const activeImage = config?.image_profiles.find((profile) => profile.active);

  const isMock = side === "image" && formKind === "mock";
  const showBaseUrl = !isMock && !(side === "image" && formKind === "ark");
  const showModel = !isMock;
  const showApiKey = showBaseUrl;

  const resetProbeState = () => {
    setModels([]);
    setTestResult(null);
  };

  const openPicker = () => {
    setPickerSearch("");
    setPickerCategory("all");
    setPickerOpen(true);
  };

  const chooseCatalogItem = (item: ProviderCatalogItem) => {
    setPickerOpen(false);
    setEditing(null);
    setFormKind(item.kind);
    resetProbeState();
    form.resetFields();
    form.setFieldsValue({
      name: item.name,
      kind: item.kind,
      base_url: item.base_url,
      model: item.model,
      api_key: "",
    });
    setModalOpen(true);
  };

  const openEdit = (profile: ProviderProfile) => {
    setEditing(profile);
    setFormKind(profile.kind);
    resetProbeState();
    form.resetFields();
    form.setFieldsValue({
      name: profile.name,
      kind: profile.kind,
      base_url: profile.kind === "mock" ? "" : profile.base_url,
      model: profile.kind === "mock" ? "mock" : profile.model,
      api_key: "",
    });
    setModalOpen(true);
  };

  const handleKindChange = (value: string) => {
    setFormKind(value);
    resetProbeState();
    if (editing) return;
    const preset = presets.find((item) => item.value === value);
    if (!preset) return;
    form.setFieldsValue({
      name: preset.defaults.name,
      base_url: preset.defaults.base_url ?? "",
      model: preset.defaults.model,
    });
  };

  const buildProbePayload = (
    values: Partial<ProfileFormValues>,
  ): ProviderProbePayload => ({
    profile_id: editing?.id ?? null,
    kind: values.kind ?? formKind,
    base_url: values.base_url ?? "",
    model: (values.model ?? "").trim(),
    api_key: values.api_key?.trim() ? values.api_key.trim() : null,
  });

  const submit = async () => {
    const values = await form.validateFields().catch(() => null);
    if (!values) return;
    const payload: ProfilePayload = {
      name: values.name,
      kind: values.kind,
      base_url: values.base_url ?? "",
      model: values.model ?? "",
      api_key: values.api_key?.trim() ? values.api_key.trim() : null,
    };
    setSaving(true);
    try {
      const updated = editing
        ? side === "llm"
          ? await api.updateLlmProfile(editing.id, payload)
          : await api.updateImageProfile(editing.id, payload)
        : side === "llm"
          ? await api.createLlmProfile(payload)
          : await api.createImageProfile(payload);
      setConfig(updated);
      setModalOpen(false);
      message.success(editing ? "供应商配置已保存" : "供应商已添加");
    } catch (error) {
      message.error(errorText(error));
    } finally {
      setSaving(false);
    }
  };

  const testConnection = async () => {
    const values = form.getFieldsValue();
    if (showBaseUrl && !(values.base_url ?? "").trim()) {
      message.error("请先填写 Base URL");
      return;
    }
    const payload = buildProbePayload(values);
    setTesting(true);
    setTestResult(null);
    try {
      const result =
        side === "llm"
          ? await api.testLlmProfile(payload)
          : await api.testImageProfile(payload);
      setTestResult(result);
    } catch (error) {
      setTestResult({ ok: false, message: errorText(error) });
    } finally {
      setTesting(false);
    }
  };

  const fetchModels = async () => {
    const values = form.getFieldsValue();
    if (showBaseUrl && !(values.base_url ?? "").trim()) {
      message.error("请先填写 Base URL");
      return;
    }
    const payload = buildProbePayload(values);
    setModelsLoading(true);
    setModels([]);
    try {
      const result =
        side === "llm"
          ? await api.listLlmModels(payload)
          : await api.listImageModels(payload);
      setModels(result.models);
      if (result.models.length === 0) {
        message.warning("接口返回了空的模型列表，可手动填写模型名");
      } else {
        message.success(`获取到 ${result.models.length} 个模型，选择后自动填入模型名`);
      }
    } catch (error) {
      message.error(errorText(error));
    } finally {
      setModelsLoading(false);
    }
  };

  const testProfile = async (profile: ProviderProfile) => {
    setBusy(`test:${profile.id}`);
    try {
      const payload: ProviderProbePayload = {
        profile_id: profile.id,
        kind: profile.kind,
        base_url: profile.base_url,
        model: profile.model,
        api_key: null,
      };
      const result =
        side === "llm"
          ? await api.testLlmProfile(payload)
          : await api.testImageProfile(payload);
      if (result.ok) {
        message.success(result.message);
      } else {
        message.error(result.message);
      }
    } catch (error) {
      message.error(errorText(error));
    } finally {
      setBusy("");
    }
  };

  const runAction = async (
    key: string,
    action: () => Promise<ModelConfig>,
    successText: string,
  ) => {
    setBusy(key);
    try {
      setConfig(await action());
      message.success(successText);
    } catch (error) {
      message.error(errorText(error));
    } finally {
      setBusy("");
    }
  };

  const activateProfile = (profile: ProviderProfile) => {
    runAction(
      `activate:${profile.id}`,
      () =>
        side === "llm"
          ? api.activateLlmProfile(profile.id)
          : api.activateImageProfile(profile.id),
      `已启用「${profile.name}」，后续任务将使用最新配置`,
    );
  };

  const duplicateProfile = (profile: ProviderProfile) => {
    runAction(
      `copy:${profile.id}`,
      () =>
        side === "llm"
          ? api.duplicateLlmProfile(profile.id)
          : api.duplicateImageProfile(profile.id),
      `已复制「${profile.name}」`,
    );
  };

  const confirmDelete = (profile: ProviderProfile) => {
    modal.confirm({
      title: `删除供应商「${profile.name}」？`,
      content: "只删除这条保存的配置，不会清空本地 .env 中的 API Key。",
      okText: "删除",
      okButtonProps: { danger: true },
      cancelText: "取消",
      onOk: () =>
        runAction(
          `delete:${profile.id}`,
          () =>
            side === "llm"
              ? api.deleteLlmProfile(profile.id)
              : api.deleteImageProfile(profile.id),
          "已删除供应商配置",
        ),
    });
  };

  const keyPlaceholder =
    editing && editing.kind === formKind && editing.api_key_set
      ? `已配置（${editing.api_key_hint}），留空保持不变`
      : formKind === "openai_compatible"
        ? "输入 API Key（本地服务可留空）"
        : "输入 API Key";

  const modelPlaceholder =
    side === "llm"
      ? formKind === "ark"
        ? "例如 doubao-seed-2-1-pro-260915"
        : formKind === "deepseek"
          ? "deepseek-flash"
          : "模型 ID，例如 glm-4.7"
      : formKind === "ark"
        ? "doubao-seedream-5-0-pro-260628"
        : "图像模型 ID";

  const catalogItems =
    side === "llm" ? LLM_PROVIDER_CATALOG : IMAGE_PROVIDER_CATALOG;
  const catalogQuery = pickerSearch.trim().toLowerCase();
  const filteredCatalog = catalogItems.filter((item) => {
    if (pickerCategory !== "all" && item.category !== pickerCategory) {
      return false;
    }
    if (!catalogQuery) return true;
    return `${item.name} ${item.subtitle} ${item.keywords} ${item.base_url} ${item.kind}`
      .toLowerCase()
      .includes(catalogQuery);
  });
  const categoryCounts: Record<string, number> = {};
  for (const category of PROVIDER_CATEGORIES) {
    categoryCounts[category.key] =
      category.key === "all"
        ? catalogItems.length
        : catalogItems.filter((item) => item.category === category.key).length;
  }
  const pickerGroups: {
    key: string;
    label?: string;
    items: ProviderCatalogItem[];
  }[] = [];
  if (pickerCategory === "all") {
    const customItems = filteredCatalog.filter(
      (item) => item.category === "custom",
    );
    if (customItems.length) {
      pickerGroups.push({ key: "custom", items: customItems });
    }
    for (const category of PROVIDER_CATEGORIES) {
      if (category.key === "all" || category.key === "custom") continue;
      const items = filteredCatalog.filter(
        (item) => item.category === category.key,
      );
      if (items.length) {
        pickerGroups.push({
          key: category.key,
          label: category.label,
          items,
        });
      }
    }
  } else if (filteredCatalog.length) {
    const currentCategory = PROVIDER_CATEGORIES.find(
      (category) => category.key === pickerCategory,
    );
    pickerGroups.push({
      key: pickerCategory,
      label: pickerCategory === "custom" ? undefined : currentCategory?.label,
      items: filteredCatalog,
    });
  }

  return (
    <Space direction="vertical" size={16} className="page-stack provider-page">
      <div className="page-heading">
        <div>
          <Typography.Title level={2}>模型配置</Typography.Title>
          <Typography.Paragraph type="secondary">
            像切换器一样保存多套供应商配置；点击「启用」切换当前使用的供应商，配置写入本地
            .env，API 与 worker 后续任务即时生效。
          </Typography.Paragraph>
          {config && (
            <Space wrap size={8}>
              <Tag color="blue">
                当前文本 · {activeLlm?.name ?? config.llm_provider}
              </Tag>
              <Tag color="purple">
                当前图像 · {activeImage?.name ?? config.image_provider}
              </Tag>
              <Tag>配音 · 本地 IndexTTS2</Tag>
              {!config.web_search_available && (
                <Tag color="gold">联网图片搜索仅文本启用 DeepSeek 时可用</Tag>
              )}
            </Space>
          )}
        </div>
        <Space>
          <Button icon={<ReloadOutlined />} loading={loading} onClick={load}>
            刷新
          </Button>
          <Button
            type="primary"
            icon={<PlusOutlined />}
            disabled={loading}
            onClick={openPicker}
          >
            添加供应商
          </Button>
        </Space>
      </div>

      <Tabs
        activeKey={side}
        onChange={(key) => setSide(key as Side)}
        items={[
          {
            key: "llm",
            label: `文本 / Remotion（${config?.llm_profiles.length ?? 0}）`,
          },
          {
            key: "image",
            label: `图像生成（${config?.image_profiles.length ?? 0}）`,
          },
        ]}
      />

      <div className="provider-panel">
        <div className="provider-panel-head">
          <div>
            <div className="provider-panel-title">
              {side === "llm"
                ? "文本 / Remotion 供应商"
                : "图像生成供应商"}
            </div>
            <div className="provider-panel-desc">
              {side === "llm"
                ? "脚本、分镜、Asset Agent 与 Remotion codegen 共用当前启用的供应商。"
                : "Asset Agent 与素材生成调用当前启用的图像供应商。"}
            </div>
          </div>
          <Typography.Text type="secondary" className="provider-panel-note">
            启用后写入本地 .env；配音固定本地 IndexTTS2
          </Typography.Text>
        </div>
        <div className="provider-list">
          {profiles.length === 0 && (
            <div className="provider-empty">
              还没有供应商配置，点击右上角「添加供应商」。
            </div>
          )}
          {profiles.map((profile) => (
            <div
              key={profile.id}
              className={`provider-row${profile.active ? " active" : ""}`}
            >
              <ProviderIcon
                className={`provider-badge provider-badge-${profile.kind}`}
                icon={profileCatalogIcon(side, profile)}
                monogram={badgeChar(profile.name)}
              />
              <div className="provider-main">
                <div className="provider-name-line">
                  <span className="provider-name">{profile.name}</span>
                  <Tag className="provider-kind-tag">
                    {kindTag(side, profile.kind)}
                  </Tag>
                  {profile.active && (
                    <Tag color="blue" icon={<CheckOutlined />}>
                      使用中
                    </Tag>
                  )}
                </div>
                <div className="provider-meta">
                  {profile.kind === "mock" ? (
                    <span>本地占位图，不调用外部图像服务</span>
                  ) : (
                    <>
                      <span>{profile.base_url || "未配置 Base URL"}</span>
                      <span className="provider-meta-sep">/</span>
                      <span>{profile.model || "未配置模型"}</span>
                      <span className="provider-meta-sep">/</span>
                      <span>
                        {profile.api_key_set
                          ? `Key ${profile.api_key_hint}`
                          : "未配置 Key"}
                      </span>
                    </>
                  )}
                </div>
              </div>
              <Space className="provider-actions" size={4}>
                {profile.active ? (
                  <Tag color="blue" icon={<CheckOutlined />}>
                    已启用
                  </Tag>
                ) : (
                  <Tooltip title="切换为当前供应商并写入 .env">
                    <Button
                      size="small"
                      type="primary"
                      ghost
                      icon={<PlayCircleOutlined />}
                      loading={busy === `activate:${profile.id}`}
                      disabled={busy !== "" && busy !== `activate:${profile.id}`}
                      onClick={() => activateProfile(profile)}
                    >
                      启用
                    </Button>
                  </Tooltip>
                )}
                {profile.kind !== "mock" && (
                  <Tooltip title="测试连接（验证 API Key 是否可用）">
                    <Button
                      size="small"
                      icon={<ThunderboltOutlined />}
                      loading={busy === `test:${profile.id}`}
                      onClick={() => testProfile(profile)}
                    />
                  </Tooltip>
                )}
                <Tooltip title="编辑">
                  <Button
                    size="small"
                    icon={<EditOutlined />}
                    onClick={() => openEdit(profile)}
                  />
                </Tooltip>
                <Tooltip title="复制配置">
                  <Button
                    size="small"
                    icon={<CopyOutlined />}
                    loading={busy === `copy:${profile.id}`}
                    onClick={() => duplicateProfile(profile)}
                  />
                </Tooltip>
                <Tooltip
                  title={
                    profile.active
                      ? "使用中的配置不能删除，请先启用其他供应商"
                      : "删除"
                  }
                >
                  <Button
                    size="small"
                    danger
                    icon={<DeleteOutlined />}
                    disabled={profile.active || busy === `delete:${profile.id}`}
                    onClick={() => confirmDelete(profile)}
                  />
                </Tooltip>
              </Space>
            </div>
          ))}
        </div>
      </div>

      <Modal
        open={pickerOpen}
        forceRender
        className="provider-picker-modal"
        title={null}
        footer={null}
        width={940}
        onCancel={() => setPickerOpen(false)}
      >
        <div className="provider-picker">
          <div className="provider-picker-search">
            <Input
              size="large"
              allowClear
              prefix={<SearchOutlined />}
              placeholder="搜索名称或网址，例如 kimi、智谱、openrouter"
              value={pickerSearch}
              onChange={(event) => setPickerSearch(event.target.value)}
            />
          </div>
          <div className="provider-picker-body">
            <div className="provider-picker-sidebar">
              {PROVIDER_CATEGORIES.map((category) => (
                <button
                  key={category.key}
                  type="button"
                  className={`provider-category${
                    pickerCategory === category.key ? " active" : ""
                  }`}
                  onClick={() => setPickerCategory(category.key)}
                >
                  <span>{category.label}</span>
                  <span className="provider-category-count">
                    {categoryCounts[category.key]}
                  </span>
                </button>
              ))}
            </div>
            <div className="provider-picker-content">
              {pickerGroups.length === 0 ? (
                <div className="provider-picker-empty">
                  没有找到匹配的供应商，可试试「自定义配置」手动填写地址。
                </div>
              ) : (
                pickerGroups.map((group) => (
                  <div className="provider-picker-section" key={group.key}>
                    {group.label && (
                      <div className="provider-picker-section-title">
                        {group.label}
                      </div>
                    )}
                    <div className="provider-catalog-grid">
                      {group.items.map((item) => (
                        <button
                          key={item.id}
                          type="button"
                          className="provider-catalog-card"
                          onClick={() => chooseCatalogItem(item)}
                        >
                          <ProviderIcon
                            className="provider-catalog-icon"
                            icon={item.icon}
                            monogram={item.monogram}
                            color={item.color}
                          />
                          <span className="provider-catalog-main">
                            <span className="provider-catalog-name-line">
                              <span className="provider-catalog-name">
                                {item.name}
                              </span>
                              {item.badge && (
                                <span className="provider-catalog-badge">
                                  {item.badge}
                                </span>
                              )}
                            </span>
                            <span className="provider-catalog-subtitle">
                              {item.subtitle}
                            </span>
                          </span>
                        </button>
                      ))}
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </Modal>

      <Modal
        open={modalOpen}
        forceRender
        className="provider-modal"
        title={
          editing
            ? `编辑${side === "llm" ? "文本" : "图像"}供应商`
            : `添加${side === "llm" ? "文本" : "图像"}供应商`
        }
        onCancel={() => setModalOpen(false)}
        footer={
          <div className="provider-modal-footer">
            <div>
              {!isMock && (
                <Button
                  icon={<ThunderboltOutlined />}
                  loading={testing}
                  disabled={saving}
                  onClick={testConnection}
                >
                  测试连接
                </Button>
              )}
            </div>
            <Space>
              <Button onClick={() => setModalOpen(false)} disabled={saving}>
                取消
              </Button>
              <Button type="primary" loading={saving} onClick={submit}>
                {editing ? "保存" : "添加"}
              </Button>
            </Space>
          </div>
        }
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={submit}
          onValuesChange={(changed) => {
            setTestResult(null);
            if ("kind" in changed || "base_url" in changed) {
              setModels([]);
            }
          }}
        >
          <Form.Item
            name="name"
            label="供应商名称"
            rules={[
              { required: true, whitespace: true, message: "请输入供应商名称" },
            ]}
          >
            <Input placeholder="例如 硅基流动 / 公司内部网关" maxLength={100} />
          </Form.Item>
          <Form.Item
            name="kind"
            label="供应商类型"
            rules={[{ required: true, message: "请选择供应商类型" }]}
          >
            <Select
              options={presets.map((preset) => ({
                value: preset.value,
                label: preset.label,
              }))}
              onChange={handleKindChange}
            />
          </Form.Item>

          {showBaseUrl && (
            <Form.Item
              name="base_url"
              label="Base URL"
              rules={[
                { required: true, whitespace: true, message: "请输入 Base URL" },
                {
                  pattern: /^https?:\/\//,
                  message: "Base URL 必须以 http:// 或 https:// 开头",
                },
              ]}
              extra={
                side === "llm"
                  ? `调用 {Base URL}/chat/completions${
                      formKind === "openai_compatible"
                        ? "；适用于硅基流动、OpenRouter、Ollama 等兼容服务"
                        : ""
                    }`
                  : "调用 {Base URL}/images/generations；支持返回 url 或 b64_json"
              }
            >
              <Input placeholder="https://api.example.com/v1" />
            </Form.Item>
          )}

          {side === "image" && formKind === "ark" && (
            <Typography.Paragraph type="secondary" className="provider-form-note">
              Seedream 与文本方舟共用 ARK_BASE_URL / ARK_API_KEY，这里只需填写图像模型名。
            </Typography.Paragraph>
          )}

          {showApiKey && (
            <Form.Item
              name="api_key"
              label={
                formKind === "openai_compatible" ? "API Key（可选）" : "API Key"
              }
            >
              <Input.Password
                autoComplete="new-password"
                placeholder={keyPlaceholder}
              />
            </Form.Item>
          )}

          {showModel && (
            <>
              <Form.Item
                label={side === "image" ? "图像模型名" : "模型名"}
                required
              >
                <Space.Compact style={{ width: "100%" }}>
                  <Form.Item
                    name="model"
                    noStyle
                    rules={[
                      {
                        required: true,
                        whitespace: true,
                        message: "请输入模型名",
                      },
                    ]}
                  >
                    <Input placeholder={modelPlaceholder} />
                  </Form.Item>
                  <Button
                    icon={<CloudDownloadOutlined />}
                    loading={modelsLoading}
                    onClick={fetchModels}
                  >
                    获取模型列表
                  </Button>
                </Space.Compact>
              </Form.Item>
              {models.length > 0 && (
                <Form.Item
                  label={`从模型列表选择（${models.length}）`}
                  className="provider-model-select"
                >
                  <Select
                    showSearch
                    allowClear
                    placeholder="选择后自动填入模型名"
                    value={
                      modelValue && models.includes(modelValue)
                        ? modelValue
                        : undefined
                    }
                    options={models.map((name) => ({
                      value: name,
                      label: name,
                    }))}
                    onChange={(value) => {
                      form.setFieldsValue({ model: value ?? "" });
                      setTestResult(null);
                    }}
                    filterOption={(input, option) =>
                      String(option?.label ?? "")
                        .toLowerCase()
                        .includes(input.toLowerCase())
                    }
                  />
                </Form.Item>
              )}
            </>
          )}

          {isMock && (
            <Typography.Paragraph type="secondary" className="provider-form-note">
              Mock 为本地占位图，不调用外部图像服务。
            </Typography.Paragraph>
          )}

          {testResult && (
            <div
              className={`provider-test-result${
                testResult.ok ? "" : " fail"
              }`}
            >
              {testResult.ok ? <CheckCircleFilled /> : <CloseCircleFilled />}
              <span>{testResult.message}</span>
            </div>
          )}
        </Form>
      </Modal>
    </Space>
  );
}
