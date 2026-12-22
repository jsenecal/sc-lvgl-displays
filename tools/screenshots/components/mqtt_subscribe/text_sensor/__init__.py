import esphome.codegen as cg
from esphome.components import text_sensor
import esphome.config_validation as cv
from esphome.const import CONF_QOS, CONF_TOPIC

from .. import HostMqttClient, mqtt_subscribe_ns

CONF_MQTT_PARENT_ID = "mqtt_parent_id"

MQTTSubscribeTextSensor = mqtt_subscribe_ns.class_(
    "MQTTSubscribeTextSensor", text_sensor.TextSensor, cg.Component
)

CONFIG_SCHEMA = (
    text_sensor.text_sensor_schema()
    .extend(
        {
            cv.GenerateID(): cv.declare_id(MQTTSubscribeTextSensor),
            cv.GenerateID(CONF_MQTT_PARENT_ID): cv.use_id(HostMqttClient),
            cv.Required(CONF_TOPIC): cv.string,
            cv.Optional(CONF_QOS, default=0): cv.int_range(0, 2),
        }
    )
    .extend(cv.COMPONENT_SCHEMA)
)


async def to_code(config):
    var = await text_sensor.new_text_sensor(config)
    await cg.register_component(var, config)
    parent = await cg.get_variable(config[CONF_MQTT_PARENT_ID])
    cg.add(parent.add_subscriber(config[CONF_TOPIC], var))
