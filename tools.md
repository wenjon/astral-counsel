# 工具与连接信息

## Oracle 主机 SSH（luckplusone.cfifa.com）

用于运行 WordPress 插件的 PHP 测试与运维。

| 项 | 值 |
|---|---|
| 主机域名 | `luckplusone.cfifa.com` |
| 主机 IP | `144.24.21.154` |
| 端口 | `22` |
| SSH 用户 | `ubuntu` |
| 认证方式 | 私钥 + passphrase（**密码登录已禁用**）|
| 私钥路径 | `E:\Users\Administrator\Downloads\ssh-key-2026-10-04.key` |
| 私钥格式 | RSA (PKCS#1 `BEGIN RSA PRIVATE KEY`) |
| 指纹 | `8fc83a4a8fdd966e9e0e456742612977` |
| passphrase | 不写入本仓库；本机临时存放于 `D:\tmp\.oracle_cred` |

> 说明：passphrase 属于敏感凭据，不进 git。若本机临时文件被清理，需重新向用户索取。

### 本机连接辅助脚本

- `D:\tmp\oss.py`：封装 paramiko 连接，用法 `python oss.py "<command>"` 或 `python oss.py --script <local.sh>`。
  凭据从 `D:\tmp\.oracle_cred` 读取，默认用户 `ubuntu`、私钥即上表路径。

### 主机环境（2026-11-28 勘察）

- 系统：Ubuntu aarch64（Oracle Cloud），内核 6.17，`instance-20261004-2115`
- PHP 8.3.6（含 mysqli / pdo_mysql / mbstring / xml / zip / curl / gd / dom 等扩展）
- WP-CLI 2.12.0、MariaDB 10.11 客户端、git、curl、unzip 均已装
- 缺：composer、phpunit（未安装）
- WordPress 7.1.5 生产站点：`/srv/www/luckplusone`
- 数据库：`fbonomy_wp`（生产库，**禁止直接在其上跑测试**）
- `ubuntu` 用户无 mysql root 权限（`mysql -e` 报 1698），测试库需另想办法
