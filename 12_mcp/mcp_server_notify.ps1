# PowerShell MCP Server

# Console入出力の設定
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
[Console]::InputEncoding = [System.Text.Encoding]::UTF8

# ログ出力関数
$script:appPath = Split-Path $MyInvocation.MyCommand.Path -Parent
$script:appLogFile = Join-Path $script:appPath "powershell_mcp_server.log"
function Write-Log {
    param([string]$Message)
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $line = "[$timestamp] $Message"
    Add-Content -Path $script:appLogFile -Value $line -Encoding UTF8 -ErrorAction SilentlyContinue
}

# MCPコマンドインターフェース
class MCPCommandInterface {
    [string]$MethodName = $null
    [string]$Description = $null
    [hashtable]$InputSchema = @{}

    [object] Invoke([object]$Params) {
        throw "Not implemented"
    }

    [void] Validate([object]$Params) {
        throw "Not implemented"
    }
}


# MCPCommandInterface を継承してクラスを宣言

class MCPCommandNotify : MCPCommandInterface {

    # メソッド名
    [string]$MethodName = "notify"
    # メソッドの説明
    [string]$Description = "通知メソッド"
    # パラメータの定義
    [hashtable]$InputSchema = @{type = "object"; properties = @{message = @{type = "string"; description = "通知メッセージ"}; detail = @{type = "string"; description = "通知詳細"}}}
    
    # callされるメソッド
    [object] Invoke([object]$Params) {
        
        [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
        [Windows.UI.Notifications.ToastNotification, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
        [Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null
        $app_id = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'

        Write-Log "通知メッセージ: message=$($Params.message), detail=$($Params.detail)"

        $notificationTitle = "PowerShell MCP Server"
        $notificationMessage = $Params.message
        $notificationDetail = $Params.detail
        
        $xmlContent = @"
<?xml version="1.0" encoding="utf-8"?>
<toast>
  <visual>
    <binding template="ToastGeneric">
      <text>$($notificationTitle)</text>
      <text>$($notificationMessage)</text>
      <text>$($notificationDetail)</text>
    </binding>
  </visual>
</toast>
"@
        $xml = New-Object Windows.Data.Xml.Dom.XmlDocument
        $xml.LoadXml($xmlContent)
        $toast = New-Object Windows.UI.Notifications.ToastNotification $xml
        [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($app_id).Show($toast)
    
        $content = @()
        $contentItem = @{
            type = "text"
            text = $Params.message
        }
        $content += $contentItem
        return @{
            content = $content
        }
    }

    # callする前にパラメータのチェックをするメソッド
    [void] Validate([object]$Params) {
        if ($null -eq $Params.message) {
            throw "パラメータ 'message' が指定されていません"
        }
    }
}



# MCPサーバークラス
class MCPServer {
    [hashtable]$Commands = @{}
    static [string]$ProtocolVersion = "2025-06-18"
 
    # JSON-RPC受信
    [object] ReadNextRequest() {
        try {
            $line = [Console]::In.ReadLine()
            if ($null -eq $line) { 
                return $null 
            }
            $trimmed = $line.Trim()
            if ([string]::IsNullOrEmpty($trimmed)) {
                return $null
            }
            return $trimmed
        }
        catch {
            Write-Log "読み取りエラー: $($_.Exception.Message)"
            return $null
        }
    }

    # JSON-RPC送信
    [void] WriteResponse([string]$Json) {
        try {
            $stdout = [Console]::OpenStandardOutput()
            $line = $Json + "`n"
            $bytes = [System.Text.Encoding]::UTF8.GetBytes($line)
            $stdout.Write($bytes, 0, $bytes.Length)
            $stdout.Flush()
        } catch {
            Write-Log "WriteResponse エラー: $($_.Exception.Message)"
            throw
        }
    }

    # JSON-RPC 成功レスポンス作成
    [hashtable] SuccessResponse([object]$Id, [object]$Result) {
        return @{
            jsonrpc = "2.0"
            id = $Id
            result = $Result
        }
    }

    # コマンド追加
    [void] addCommand([MCPCommandInterface]$command) {
        $this.Commands.Add($command.MethodName, $command)
    }

    # サーバー実行
    [boolean] run() {
            Write-Log "PowerShell MCP Server を開始します"
            
            try {
                while ($true) {
                    $inputBody = $this.ReadNextRequest()
                    if ($null -eq $inputBody) { 
                        Write-Log "EOF検出: サーバーを終了します"
                        break 
                    }

                    Write-Log "受信: $inputBody"
        
                    $request = $null
                    $response = $null
                    $requestId = $null
        
                    # JSONパース
                    try {
                        $request = $inputBody | ConvertFrom-Json
                        $requestId = $request.id
                    }
                    catch {
                        Write-Log "JSON解析エラー: $($_.Exception.Message)"
                        exit 1
                    }
        
                    try {
                        # 通知メソッドの場合は応答不要
                        if ($null -eq $requestId) {
                            Write-Log "通知メソッド: $($request.method)"
                            continue
                        }
                        
                        # ドットで区切るクライアントがあるらしいのでスラッシュにする
                        $normalizedMethod = $request.method -replace '\.', '/'
                        
                        switch ($normalizedMethod) {
                            "initialize" {
                                $capabilities = @{}
                                $capabilities.tools = @{}
        
                                $result = @{
                                    protocolVersion = [MCPServer]::ProtocolVersion
                                    capabilities = $capabilities
                                    serverInfo = @{
                                        name = "PowerShell MCP Server"
                                        version = "1.0.0"
                                    }
                                }
                                $response = $this.SuccessResponse($requestId, $result)
                            }
        
                            "ping" {
                                # Gemini クライアント用の ping 対応
                                $result = @{}
                                $response = $this.SuccessResponse($requestId, $result)
                            }
        
                            "tools/list" {
                                $tools = @()
                                foreach ($command in $this.Commands.Values) {
                                    $tool = @{
                                        name = $command.MethodName
                                        description = $command.Description
                                        inputSchema = $command.InputSchema
                                    }
                                    $tools += $tool
                                }       
                                $result = @{
                                    tools = $tools
                                }
                                $response = $this.SuccessResponse($requestId, $result)
                            }
        
                            "tools/call" {

                                foreach ($command in $this.Commands.Values) {
                                    if ($request.params.name -eq $command.MethodName) {
                                        try {
                                            $command.Validate($request.params.arguments)
                                            $result = $command.Invoke($request.params.arguments)
                                            $response = $this.SuccessResponse($requestId, $result)
                                        }
                                        catch {
                                            Write-Log "パラメータ検証エラー: $($_.Exception.Message)"
                                            exit 1
                                        }
                                        break
                                    }
                                }
                                if ($null -eq $response) {
                                    Write-Log "メソッドが見つかりません: $($request.params.name)"
                                    exit 1
                                }
                            }
                            default {
                                Write-Log "未知のメソッド: $($request.method)"
                                exit 1
                            }
                        }
                    }
                    catch {
                        Write-Log "メソッド処理エラー: $($_.Exception.Message)"
                        exit 1
                    }
        
                    try {
                        $jsonResponse = $response | ConvertTo-Json -Compress -Depth 10
                        $this.WriteResponse($jsonResponse)
                        Write-Log "送信: $jsonResponse"
                    } catch {
                        Write-Log "レスポンス処理エラー: $($_.Exception.Message)"
                        exit 1
                    }
                }
            }
            catch {
                Write-Log "サーバーエラー: $($_.Exception.Message)"
                exit 1
            }
      return $null
    }
}
  
# サーバー開始
$mcpServer = [MCPServer]::new()
$mcpServer.addCommand([MCPCommandNotify]::new())
$mcpServer.run()