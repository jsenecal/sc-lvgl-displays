"""Host stand-in for MQTT, for screenshots only.

ESPHome's mqtt component does not build for the host platform. This component takes the place
of mqtt_subscribe (as an external component) and of the mqtt client the screens refer to as
id(mqtt_client): text sensors keep their topic, and inject(topic, payload) hands a payload to
every sensor subscribed to that topic, so a scenario drives the screens through the same
on_value actions a bridge message would. mqtt.publish only logs.
"""

from esphome import automation
import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.const import CONF_ID, CONF_PAYLOAD, CONF_QOS, CONF_RETAIN, CONF_TOPIC

CODEOWNERS = []

mqtt_subscribe_ns = cg.esphome_ns.namespace("mqtt_subscribe")
HostMqttClient = mqtt_subscribe_ns.class_("HostMqttClient", cg.Component)

CONF_CONNECTED = "connected"

CONFIG_SCHEMA = cv.Schema(
    {
        cv.GenerateID(): cv.declare_id(HostMqttClient),
        cv.Optional(CONF_CONNECTED, default=True): cv.boolean,
    }
).extend(cv.COMPONENT_SCHEMA)


async def to_code(config):
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    cg.add(var.set_connected(config[CONF_CONNECTED]))


def _std_string(config, value):
    return f"std::string({cg.safe_exp(value)})"


automation.register_apply_action(
    "mqtt.publish",
    cv.Schema(
        {
            cv.GenerateID(): cv.use_id(HostMqttClient),
            cv.Required(CONF_TOPIC): cv.templatable(cv.string),
            cv.Required(CONF_PAYLOAD): cv.templatable(cv.string),
            cv.Optional(CONF_QOS, default=0): cv.templatable(cv.int_range(0, 2)),
            cv.Optional(CONF_RETAIN, default=False): cv.templatable(cv.boolean),
        }
    ),
    automation.ApplyCall(
        "publish({}, {})",
        (
            (CONF_TOPIC, "std::string", _std_string),
            (CONF_PAYLOAD, "std::string", _std_string),
        ),
    ),
)
