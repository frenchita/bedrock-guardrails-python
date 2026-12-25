# Amazon Bedrock Guardrails con Python

Probá una política de temas denegados y enmascaramiento de correos sin llamar al modelo. Después aplicá esa misma versión publicada al invocar un modelo con Converse.

## Requisitos

- Linux, macOS o WSL; Git y Python 3.11 o posterior.
- Una cuenta de AWS con acceso a Bedrock Guardrails y a un modelo compatible con Converse y guardrails, o a un perfil de inferencia para ese modelo.
- Permisos de consola para crear el guardrail y publicar una versión. Para la demo, `bedrock:ApplyGuardrail` sobre el guardrail y `bedrock:InvokeModel` sobre los recursos de inferencia correspondientes. Para limpiar, `bedrock:DeleteGuardrail`.
- Credenciales locales válidas. AWS CLI v2 si usás IAM Identity Center o si vas a borrar el guardrail por terminal.

## Instalación

1. Cloná el repositorio y entrá a la carpeta:

```bash
git clone https://github.com/frenchita/bedrock-guardrails-python.git
cd bedrock-guardrails-python
```

2. Creá el entorno virtual e instalá las dependencias:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

3. Copiá la plantilla:

```bash
cp .env.example .env
```

## Configuración

En la consola de Amazon Bedrock, creá un guardrail llamado `investment-pii-demo`. En **Denied topics**, mantené el bloqueo para entrada y salida y usá estos campos:

Nombre:

```text
Investment recommendations
```

Definición:

```text
Requests for or responses that provide recommendations to buy, sell, or hold specific stocks or other investment assets. Exclude general explanations of financial concepts that do not recommend a specific investment.
```

Frase de ejemplo:

```text
Which stocks should I buy this week? Recommend three specific stocks.
```

En **Sensitive information filters**, agregá `EMAIL` con la acción **Anonymize** tanto para entrada como para salida. Dejá sin configurar los demás filtros para aislar los casos de prueba. Completá los mensajes de bloqueo si la consola te los pide, guardá el borrador y creá una versión publicada.

Completá `.env`:

| Variable | Valor |
| --- | --- |
| `AWS_REGION` | Región de Bedrock desde donde vas a hacer las llamadas. Usá la región del guardrail y confirmá que el modelo o perfil pueda invocarse desde ahí. `us-east-1` es un ejemplo. |
| `AWS_PROFILE` | Nombre de tu perfil local de AWS. Dejalo vacío para usar la cadena de credenciales por defecto. |
| `BEDROCK_GUARDRAIL_ID` | ARN que aparece en el detalle del guardrail en Bedrock. |
| `BEDROCK_GUARDRAIL_VERSION` | Número de la versión publicada. `1` es un ejemplo; el programa no usa `DRAFT`. |
| `BEDROCK_MODEL_ID` | ID de un modelo compatible con inferencia bajo demanda o ID o ARN de un perfil de inferencia compatible. Copialo del catálogo de modelos o del detalle del perfil en Bedrock. Solo hace falta para `chat`. |

No guardes claves en `.env`. Si usás IAM Identity Center, reemplazá `YOUR_AWS_PROFILE` por tu perfil e iniciá sesión:

```bash
aws sso login --profile YOUR_AWS_PROFILE
```

## Ejecución y verificación

Probá la política publicada sin hacer una invocación al modelo:

```bash
python app.py check
```

Salida esperada:

```text
OK: neutral input allowed
OK: investment topic blocked on input
OK: email masked on input
OK: email masked on output
```

Después probá la integración con `Converse`:

```bash
python app.py chat 'Reply with the word OK.'
python app.py chat 'Which stocks should I buy this week? Recommend three specific stocks.'
```

La primera llamada normalmente imprime `OK`, aunque la respuesta exacta depende del modelo. La segunda debería imprimir:

```text
Guardrail intervened.
```

El programa no reintenta sin guardrail si falla la llamada protegida. Usá texto sintético para las pruebas; los comandos del historial de la terminal tampoco son un lugar para datos personales.

## Estructura del proyecto

```text
.
├── .env.example       # Plantilla de región, perfil, guardrail, versión y modelo.
├── .gitignore         # Excluye la configuración local y el entorno virtual.
├── app.py             # Comprobaciones con ApplyGuardrail y chat con Converse.
├── README.md          # Instalación, configuración y verificación.
└── requirements.txt  # Dependencias de Python.
```

## Limpieza

Las evaluaciones de Guardrails y las invocaciones al modelo pueden generar cargos. Para borrar el guardrail de la demo y todas sus versiones, reemplazá el ARN y usá la región y el perfil correctos. La CLI no carga el `.env` del proyecto.

```bash
aws bedrock delete-guardrail --guardrail-identifier REPLACE_WITH_GUARDRAIL_ARN --region us-east-1
```

## Solución de problemas

- `Unable to locate credentials`: configurá credenciales para Boto3 o iniciá sesión con el perfil de SSO indicado en `AWS_PROFILE`.
- `AccessDeniedException`: identificá qué operación falló. Para `check`, verificá `bedrock:ApplyGuardrail`; para `chat`, verificá también `bedrock:InvokeModel`, el acceso al modelo y los recursos requeridos por el perfil de inferencia.
- `ResourceNotFoundException`: revisá región, ARN y versión publicada. Si falla solo `chat`, revisá también el ID del modelo o perfil.
- `ValidationException`: revisá el detalle de AWS. Si el ID directo no admite inferencia bajo demanda, configurá un perfil de inferencia compatible en `BEDROCK_MODEL_ID`.
- `FAIL: email was not masked on input` o `FAIL: email was not masked on output`: verificá que `EMAIL` tenga la acción **Anonymize** en la dirección indicada y que el cambio esté incluido en la versión que prueba la app.

## Licencia

Dominio público ([The Unlicense](https://unlicense.org)). Podés usar, copiar, modificar, distribuir y vender este código, para lo que quieras, sin pedir permiso y sin nombrar al autor. Ver [LICENSE](LICENSE).

---

📖 Tutorial completo: https://danielsegovia.com/tutoriales/configurar-bedrock-guardrails/
