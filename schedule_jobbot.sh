#!/bin/bash
# Adds a cron job to run JobBot at 8:00am and 12:00pm every weekday.
# Run once: bash schedule_jobbot.sh

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV_PYTHON="$SCRIPT_DIR/.venv/bin/python"
LOG_FILE="$SCRIPT_DIR/data/jobbot.log"

CRON_JOB_MORNING="0 8 * * 1-5 cd $SCRIPT_DIR && $VENV_PYTHON main.py >> $LOG_FILE 2>&1"
CRON_JOB_NOON="0 12 * * 1-5 cd $SCRIPT_DIR && $VENV_PYTHON main.py >> $LOG_FILE 2>&1"

# Add to crontab without duplicating
(crontab -l 2>/dev/null | grep -v "JobBot\|jobbot"; \
 echo "# JobBot — morning run"; echo "$CRON_JOB_MORNING"; \
 echo "# JobBot — noon run";    echo "$CRON_JOB_NOON") | crontab -

echo "✓ JobBot scheduled:"
echo "  • 8:00am weekdays"
echo "  • 12:00pm weekdays"
echo ""
echo "Logs: $LOG_FILE"
echo "To remove: crontab -e  (delete the JobBot lines)"
