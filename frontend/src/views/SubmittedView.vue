<template>
  <div class="form-page">
    <div class="crumbs">
      <router-link to="/home">首页</router-link><span>/</span><router-link to="/catalog/common">服务目录</router-link><span>/</span><b>IT服务提报</b>
    </div>
    <div class="submitted">
      <span class="submitted-icon"><check-icon /></span>
      <h2>你的服务单已提交</h2>
      <p class="submitted-tip">已提交的单据可在“工单中心”列表中查看</p>
      <div class="submitted-info">
        <div><span>标题：</span>{{ route.query.title }}</div>
        <div>
          <span>单据编码：</span><t-link theme="primary" hover="color" @click="view">{{ route.query.id }}</t-link>
          <copy-icon class="copy-icon" title="复制" @click="copy" />
        </div>
      </div>
      <div class="submitted-actions">
        <t-button theme="primary" @click="view">查看详情</t-button>
        <t-button variant="outline" theme="primary" @click="router.push('/catalog/it-service')">继续新建</t-button>
        <t-button variant="outline" theme="primary" @click="router.push('/home')">返回首页</t-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { useRoute, useRouter } from "vue-router";
import { MessagePlugin } from "tdesign-vue-next";
import { CheckIcon, CopyIcon } from "tdesign-icons-vue-next";

const route = useRoute();
const router = useRouter();

function view() {
  router.push(`/tickets/${encodeURIComponent(route.query.id)}`);
}

async function copy() {
  try {
    await navigator.clipboard.writeText(String(route.query.id));
    MessagePlugin.success("单据编码已复制");
  } catch {
    MessagePlugin.warning("浏览器未允许复制，请手动选择");
  }
}
</script>
