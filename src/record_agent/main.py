"""CLI 入口"""

import click
import uvicorn

from .config import load_config


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """Record Agent - 工作日志记录智能体"""
    pass


@cli.command()
@click.option("--host", default=None, help="绑定地址")
@click.option("--port", default=None, type=int, help="端口号")
@click.option("--with-scheduler", is_flag=True, help="同时启动调度器")
def serve(host: str | None, port: int | None, with_scheduler: bool):
    """启动 API 服务"""
    config = load_config()

    host = host or config.server.host
    port = port or config.server.port

    if with_scheduler:
        from .scheduler import Scheduler
        scheduler = Scheduler(config)
        scheduler.start()
        click.echo("调度器已启动")

    click.echo(f"启动服务: http://{host}:{port}")
    uvicorn.run(
        "record_agent.api.server:app",
        host=host,
        port=port,
        reload=False
    )


@cli.command()
def scheduler_cmd():
    """启动调度器"""
    config = load_config()

    from .scheduler import Scheduler
    s = Scheduler(config)
    s.start()

    click.echo("调度器已启动，按 Ctrl+C 停止")
    try:
        import time
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        click.echo("\n调度器已停止")
        s.stop()


@cli.command()
@click.argument("content")
def record(content: str):
    """快速记录日志"""
    config = load_config()

    from .api.agent import RecordAgent
    agent = RecordAgent(config)
    result = agent.process(content)
    click.echo(result)


@cli.command("report")
@click.option("--type", "report_type", type=click.Choice(["week", "month"]), default="week", help="报告类型")
def report(report_type: str):
    """生成报告"""
    config = load_config()

    from .api.agent import RecordAgent
    agent = RecordAgent(config)

    if report_type == "week":
        result = agent.process("生成本周总结")
    else:
        result = agent.process("生成月报")

    click.echo(result)


def main():
    """入口函数"""
    cli()


if __name__ == "__main__":
    main()
