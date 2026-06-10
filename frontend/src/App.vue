<template>
  <el-container style="height: 100vh">
    <el-header>
      <el-menu mode="horizontal" :default-active="route.path" router>
        <el-menu-item index="/schedule">赛程日历</el-menu-item>
        <el-menu-item index="/standings">积分榜</el-menu-item>
        <el-menu-item index="/knockout">淘汰赛</el-menu-item>
        <el-menu-item index="/adjustment">赛程调整</el-menu-item>
      </el-menu>
    </el-header>
    <el-main>
      <router-view />
    </el-main>
  </el-container>
</template>

<script setup lang="ts">
import { useRoute } from 'vue-router'

const route = useRoute()
</script>

<style>
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
}
.el-header {
  padding: 0;
}
</style>
