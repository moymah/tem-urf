// Worker do site: serve os arquivos de site/ e guarda o contador de visitantes.
import { DurableObject } from "cloudflare:workers";

// Um único objeto guarda o total. Ele atende um pedido por vez, então duas
// visitas ao mesmo tempo não se perdem.
export class Contador extends DurableObject {
  async ler() {
    return (await this.ctx.storage.get("total")) ?? 0;
  }

  async somar() {
    const total = (await this.ler()) + 1;
    await this.ctx.storage.put("total", total);
    return total;
  }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    // www.temurf.com leva para temurf.com, para o site ter um endereço só
    if (url.hostname === "www.temurf.com") {
      url.hostname = "temurf.com";
      return Response.redirect(url.toString(), 301);
    }

    if (url.pathname !== "/api/visitas") {
      return env.ASSETS.fetch(request);
    }

    const contador = env.CONTADOR.get(env.CONTADOR.idFromName("site"));
    let total;
    if (request.method === "POST") {
      total = await contador.somar();
    } else if (request.method === "GET") {
      total = await contador.ler();
    } else {
      return new Response("Método não permitido", { status: 405, headers: { Allow: "GET, POST" } });
    }
    return Response.json({ total }, { headers: { "Cache-Control": "no-store" } });
  },
};
